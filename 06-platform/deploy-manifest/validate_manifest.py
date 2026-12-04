"""Validate a project's deploy.yaml against the ADE DevOps standard (ADR 0001).

Usage:
    python validate_manifest.py path/to/deploy.yaml

Exit code 0 when valid (warnings may be printed), 1 when invalid.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Annotated, Literal, Union

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

NAME_PATTERN = r"^[a-z][a-z0-9-]{1,30}$"
UNIT_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9-]{0,20}$")
SCHEDULE_PATTERN = r"^(cron\(.+\)|rate\(\d+ (minute|minutes|hour|hours|day|days)\))$"
ALLOWED_ENVIRONMENTS = {"dev", "staging", "prod"}
REQUIRED_ENVIRONMENTS = {"dev", "prod"}
API_GATEWAY_MAX_TIMEOUT_SECONDS = 29
LAMBDA_MAX_TIMEOUT_SECONDS = 900
RDS_SIZES = {"t4g.micro", "t4g.small", "t4g.medium", "t4g.large"}

# Fargate CPU units -> allowed memory (MiB).
FARGATE_SIZES: dict[int, set[int]] = {
    256: {512, 1024, 2048},
    512: set(range(1024, 4097, 1024)),
    1024: set(range(2048, 8193, 1024)),
    2048: set(range(4096, 16385, 1024)),
    4096: set(range(8192, 30721, 1024)),
}

# Patterns and resources with a Terraform module in 06-platform today.
IMPLEMENTED = {"ecs-service", "rds_postgres"}


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _check_fargate_size(cpu: int, memory: int) -> None:
    if cpu not in FARGATE_SIZES:
        raise ValueError(f"cpu must be one of {sorted(FARGATE_SIZES)}")
    if memory not in FARGATE_SIZES[cpu]:
        raise ValueError(f"memory {memory} is not valid with cpu {cpu}; allowed: {sorted(FARGATE_SIZES[cpu])}")


class EcsService(Strict):
    pattern: Literal["ecs-service"]
    path: str
    port: int = Field(ge=1, le=65535)
    health: str = "/health"
    cpu: int = 512
    memory: int = 1024
    min_count: int = Field(default=1, ge=1)
    max_count: int = Field(default=1, ge=1)
    migrate_command: str | None = None
    public: bool = True

    @model_validator(mode="after")
    def _sizes(self) -> "EcsService":
        _check_fargate_size(self.cpu, self.memory)
        if self.max_count < self.min_count:
            raise ValueError("max_count must be >= min_count")
        if not self.health.startswith("/"):
            raise ValueError("health must be a path starting with /")
        return self


class EcsScheduled(Strict):
    pattern: Literal["ecs-scheduled"]
    path: str
    command: str
    schedule: str = Field(pattern=SCHEDULE_PATTERN)
    cpu: int = 512
    memory: int = 1024

    @model_validator(mode="after")
    def _sizes(self) -> "EcsScheduled":
        _check_fargate_size(self.cpu, self.memory)
        return self


class LambdaApi(Strict):
    pattern: Literal["lambda-api"]
    path: str
    memory: int = Field(default=512, ge=128, le=10240)
    timeout: int = Field(default=15, ge=1, le=API_GATEWAY_MAX_TIMEOUT_SECONDS)


class LambdaWorker(Strict):
    pattern: Literal["lambda-worker"]
    path: str
    trigger: Literal["sqs", "s3", "schedule", "eventbridge"]
    memory: int = Field(default=512, ge=128, le=10240)
    timeout: int = Field(default=60, ge=1, le=LAMBDA_MAX_TIMEOUT_SECONDS)
    schedule: str | None = Field(default=None, pattern=SCHEDULE_PATTERN)

    @model_validator(mode="after")
    def _schedule(self) -> "LambdaWorker":
        if (self.trigger == "schedule") != (self.schedule is not None):
            raise ValueError("schedule is required when trigger is 'schedule', and only then")
        return self


class StaticSite(Strict):
    pattern: Literal["static-site"]
    path: str
    build: str
    out: str


Unit = Annotated[Union[EcsService, EcsScheduled, LambdaApi, LambdaWorker, StaticSite], Field(discriminator="pattern")]


class RdsPostgres(Strict):
    type: Literal["rds_postgres"]
    size: str = "t4g.micro"
    storage_gb: int = Field(default=20, ge=20, le=1000)
    extensions: list[str] = []

    @field_validator("size")
    @classmethod
    def _size(cls, value: str) -> str:
        if value not in RDS_SIZES:
            raise ValueError(f"size must be one of {sorted(RDS_SIZES)}")
        return value


class S3Bucket(Strict):
    type: Literal["s3_bucket"]
    expire_days: int | None = Field(default=None, ge=1)


class SqsQueue(Strict):
    type: Literal["sqs_queue"]
    fifo: bool = False


Resource = Annotated[Union[RdsPostgres, S3Bucket, SqsQueue], Field(discriminator="type")]


class Manifest(Strict):
    project: str = Field(pattern=NAME_PATTERN)
    aws_region: str = Field(pattern=r"^[a-z]{2}(-[a-z]+)+-\d$")
    environments: list[str]
    units: dict[str, Unit]
    resources: dict[str, Resource] = {}

    @field_validator("environments")
    @classmethod
    def _environments(cls, value: list[str]) -> list[str]:
        unknown = set(value) - ALLOWED_ENVIRONMENTS
        if unknown:
            raise ValueError(f"unknown environments {sorted(unknown)}; allowed: {sorted(ALLOWED_ENVIRONMENTS)}")
        missing = REQUIRED_ENVIRONMENTS - set(value)
        if missing:
            raise ValueError(f"environments must include {sorted(missing)}")
        if len(value) != len(set(value)):
            raise ValueError("environments must not repeat")
        return value

    @model_validator(mode="after")
    def _cross_rules(self) -> "Manifest":
        if not self.units:
            raise ValueError("at least one unit is required")
        for name in [*self.units, *self.resources]:
            if not UNIT_NAME_PATTERN.match(name):
                raise ValueError(f"name '{name}' must match {UNIT_NAME_PATTERN.pattern}")
        clashes = set(self.units) & set(self.resources)
        if clashes:
            raise ValueError(f"names used for both a unit and a resource: {sorted(clashes)}")
        has_db = any(isinstance(r, RdsPostgres) for r in self.resources.values())
        has_compute = any(not isinstance(u, StaticSite) for u in self.units.values())
        if has_db and not has_compute:
            raise ValueError("rds_postgres needs at least one compute unit (static sites cannot reach a database)")
        for name, unit in self.units.items():
            if isinstance(unit, EcsService) and unit.migrate_command and not has_db:
                raise ValueError(f"unit '{name}' has migrate_command but the project has no rds_postgres")
        return self


def warnings_for(manifest: Manifest) -> list[str]:
    """Non-blocking findings: patterns without a module yet, risky choices."""
    found: list[str] = []
    kinds = [(n, u.pattern) for n, u in manifest.units.items()] + [(n, r.type) for n, r in manifest.resources.items()]
    for name, kind in kinds:
        if kind not in IMPLEMENTED:
            found.append(f"'{name}' uses '{kind}', which has no Terraform module in 06-platform yet")
    for name, unit in manifest.units.items():
        if isinstance(unit, EcsService) and unit.public and unit.max_count == 1 and "prod" in manifest.environments:
            found.append(f"'{name}' runs a single task in prod; consider max_count >= 2 for availability")
    return found


def load(path: Path) -> Manifest:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("deploy.yaml must be a mapping")
    return Manifest.model_validate(data)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 1
    path = Path(argv[1])
    try:
        manifest = load(path)
    except (ValidationError, ValueError, yaml.YAMLError) as error:
        print(f"INVALID {path}:\n{error}", file=sys.stderr)
        return 1
    for warning in warnings_for(manifest):
        print(f"WARNING: {warning}")
    print(f"OK {path}: {len(manifest.units)} unit(s), {len(manifest.resources)} resource(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
