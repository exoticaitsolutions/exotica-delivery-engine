"""
Storage abstraction -- writes to S3 in production, local filesystem in dev.
Set LOCAL_STORAGE_PATH to enable local dev mode.
"""

import os
from pathlib import Path
from loguru import logger
from app.core.config import settings


def _local_write(key: str, content: bytes | str) -> str:
    """Write to local filesystem. Returns the local path."""
    base = Path(settings.LOCAL_STORAGE_PATH)
    target = base / key
    target.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, str):
        target.write_text(content, encoding="utf-8")
    else:
        target.write_bytes(content)
    logger.debug(f"[LOCAL] Written: {target}")
    return str(target)


def _local_read(key: str) -> bytes:
    """Read from local filesystem."""
    target = Path(settings.LOCAL_STORAGE_PATH) / key
    return target.read_bytes()


def _s3_write(key: str, content: bytes | str) -> str:
    """Write to S3. Returns the S3 URI."""
    import boto3
    s3 = boto3.client("s3", region_name=settings.AWS_REGION)
    body = content.encode("utf-8") if isinstance(content, str) else content
    s3.put_object(Bucket=settings.S3_BUCKET, Key=key, Body=body)
    uri = f"s3://{settings.S3_BUCKET}/{key}"
    logger.debug(f"[S3] Written: {uri}")
    return uri


def _s3_read(key: str) -> bytes:
    """Read from S3."""
    import boto3
    s3 = boto3.client("s3", region_name=settings.AWS_REGION)
    response = s3.get_object(Bucket=settings.S3_BUCKET, Key=key)
    return response["Body"].read()


def write_file(key: str, content: bytes | str) -> str:
    """
    Write content to storage. Returns URI (s3://... or local path).
    Uses local filesystem if LOCAL_STORAGE_PATH is set, otherwise S3.
    """
    if settings.LOCAL_STORAGE_PATH:
        return _local_write(key, content)
    return _s3_write(key, content)


def read_file(key: str) -> bytes:
    """Read content from storage."""
    if settings.LOCAL_STORAGE_PATH:
        return _local_read(key)
    return _s3_read(key)
