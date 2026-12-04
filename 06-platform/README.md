# 06-platform: DevOps standard for generated projects

Decision record: [docs/adr/0001-devops-standard.md](../docs/adr/0001-devops-standard.md).
Version: `platform-v0.1.0` (written into each generated repo as `infra/PLATFORM_VERSION`).

A project is a set of **deploy units**, each using one pattern. A new project
type is a new combination in `deploy.yaml`, not new DevOps code.

```
deploy-manifest/      deploy.yaml rules: validate_manifest.py, examples, tests
terraform-modules/    one module per pattern or resource (copied into projects)
workflows/            ci.yml, deploy.yml, CODEOWNERS, scripts/plan_guard.py (copied into projects)
bootstrap/            CloudFormation run once per client account and environment
examples/backend-api/ what ADE generates for examples/backend-api.yaml
```

## Patterns

| Pattern / resource | Use when | Module | Status |
|---|---|---|---|
| `ecs-service` | Always-on API, AI agent, SSR frontend | `ecs_service` (+ `network`, `ecs_cluster`) | built |
| `rds_postgres` | Relational data | `rds_postgres` | built |
| (every project) | Alarms topic, monthly budget | `observability` | built |
| `static-site` | Static frontend export | `static_site` | next |
| `ecs-scheduled` | Scrapers, batch jobs | `ecs_scheduled_task` | next |
| `lambda-api` | Low or spiky traffic API | `lambda_api` | later |
| `lambda-worker` | Queue / S3 / event jobs under 15 min | `lambda_worker` | later |
| `s3_bucket`, `sqs_queue` | Files, queues | `s3_bucket`, `sqs_queue` | next |

`validate_manifest.py` rejects invalid manifests and warns when a pattern has
no module yet.

## What a generated repo gets

```
deploy.yaml
backend/ frontend/ ...         per unit
infra/
  main.tf  variables.tf  outputs.tf  .terraform.lock.hcl  PLATFORM_VERSION
  modules/<copied modules>
  envs/dev.tfvars  dev.backend.hcl  prod.tfvars  prod.backend.hcl  [staging.*]
.github/workflows/ci.yml  deploy.yml
.github/scripts/plan_guard.py
.github/CODEOWNERS
```

## Pipeline

- **Pull request:** protected-paths check, lint, tests with 80% coverage,
  `pip-audit`, gitleaks (full history), `terraform fmt/validate`, checkov,
  `terraform plan` for dev in the job summary, plan guard as a warning.
- **Merge to `main`:** plan, apply, build and push the image tagged with the
  commit SHA, run migrations as a one-off ECS task, move the service to the
  new task definition, wait until stable, smoke-test `/health`.
- **Run workflow → staging/prod:** plan, then the GitHub Environment's
  reviewers approve, then apply the saved plan, promote the dev image (no
  rebuild), migrate, deploy, smoke-test.
- **Plan guard:** before any apply, `plan_guard.py` stops a plan that deletes
  or replaces a database, bucket, VPC, subnet, load balancer, ECR repository,
  KMS key, secret, queue or similar. To do it on purpose: Run workflow with
  `allow_destroy` checked (`dev` is an option for this).
- **Rollback:** `aws ecs update-service --task-definition <previous revision>`.
  Migrations must be backward compatible (add first, remove in a later release).

## Guardrails

Assume anything a pull request can reach is reachable by generated code, and
so by whoever wrote the client's meeting notes (prompt injection).

| Risk | Guardrail |
|---|---|
| A PR edits its own workflow to use AWS credentials | Plan roles trust pull requests in **dev only**. Prod and staging roles trust `main` and their GitHub Environment. GitHub gives fork PRs no OIDC token |
| Read-only role reads client data | Plan role denies secret values, parameters, objects outside the state bucket, table items, log lines, queue messages, image layers |
| Generated code changes CI, infra or the agent's own rules | Runner refuses to commit changes to `.github/`, `infra/`, `deploy.yaml`, the kit in `.claude/` or `CLAUDE.md`. Its branches are named `ade/*`, and CI fails on protected-path changes there. `CODEOWNERS` covers the same paths |
| An approved change destroys data | Plan guard before apply; RDS deletion protection in prod; prod reviewers |
| Apply role misused | Only jobs in the GitHub Environment can assume it; IAM limited to `<project>-<env>-*` roles; no users, keys or policies |

Residual risk: a pull request in the project repo can still assume the **dev**
plan role. Keep real client data out of dev. A later step is a custom OIDC
subject that includes `job_workflow_ref`, so only a pinned reusable workflow
can plan.

## Onboarding a client account (once per project and environment)

1. The client deploys `bootstrap/client-account.yaml` in the target region
   (parameters: project, environment, repo; `CreateOidcProvider=false` after
   the first stack in that account).
2. Put the `StateBucket` output into `infra/envs/<env>.backend.hcl`.
3. In the project repo on GitHub:
   - Repository variables: `AWS_REGION`, `AWS_PLAN_ROLE_ARN_DEV`,
     `AWS_PLAN_ROLE_ARN_PROD` (and `_STAGING`).
   - Environments `dev`, `prod` (and `staging`), each with variable
     `AWS_APPLY_ROLE_ARN`. Give `prod` required reviewers and restrict it to `main`.
4. Activate the `ade-stack` tag as a cost allocation tag in Billing so the
   budget works.
5. Request an ACM certificate for the prod domain and set `certificate_arn`
   in `prod.tfvars`. Prod plans fail without it.
6. Branch protection on `main`: require a pull request, required checks
   (`ci` jobs including `protected-paths`), **Require review from Code
   Owners**, dismiss stale approvals on new pushes, no force pushes. In
   Settings → Actions, leave "Allow GitHub Actions to create and approve pull
   requests" off. Replace the team in `.github/CODEOWNERS` with a real one.

The apply role has broad rights on the services the modules use (EC2, ECS,
ECR, ELB, RDS, logs, CloudWatch, SNS) in one region, and IAM rights only on
roles named `<project>-<env>-*`. It cannot create users, keys or policies.

## Checks run on this folder

`.github/workflows/platform-ci.yml` in the ADE repo: validator tests, plan
guard tests, `terraform fmt` and `validate` on the example, cfn-lint on the
bootstrap.
Locally (Terraform 1.10.5, AWS provider 6.x) all three pass.

## Known gaps (v0.1.0)

- Not yet run against a real AWS account. Do the first deploy in a sandbox
  account before using it for a client.
- The FastAPI template reads one `DATABASE_URL`; the platform passes `DB_HOST`,
  `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`. The template's settings must
  build the URL from these (backend component work).
- No generator yet: `deploy.yaml` → `infra/` and workflows is done by hand from
  the example. The architecture agent still emits `compute.model`.
- checkov runs in soft-fail mode until its first findings are triaged.
- On the very first deploy of an environment the service starts before its
  image exists, so the first tasks fail until the deploy step finishes.
- Images promoted to prod are copied from the dev repository in the same
  account; separate dev and prod accounts need an ECR repository policy.
