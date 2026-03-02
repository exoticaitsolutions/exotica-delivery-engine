"""
Storage abstraction — S3 in production, local filesystem in dev.
Identical pattern to meeting-processor service.
"""

from pathlib import Path
from loguru import logger
from app.core.config import settings


def write_file(key: str, content: bytes | str) -> str:
    """Write to storage. Returns URI."""
    if settings.LOCAL_STORAGE_PATH:
        return _local_write(key, content)
    return _s3_write(key, content)


def read_file(key: str) -> bytes:
    """Read from storage."""
    if settings.LOCAL_STORAGE_PATH:
        return _local_read(key)
    return _s3_read(key)


def _local_write(key: str, content: bytes | str) -> str:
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
    target = Path(settings.LOCAL_STORAGE_PATH) / key
    if not target.exists():
        raise FileNotFoundError(f"Not found: {key}")
    return target.read_bytes()


def _s3_write(key: str, content: bytes | str) -> str:
    import boto3
    s3 = boto3.client("s3", region_name=settings.AWS_REGION)
    body = content.encode("utf-8") if isinstance(content, str) else content
    s3.put_object(Bucket=settings.S3_BUCKET, Key=key, Body=body)
    uri = f"s3://{settings.S3_BUCKET}/{key}"
    logger.debug(f"[S3] Written: {uri}")
    return uri


def _s3_read(key: str) -> bytes:
    import boto3
    s3 = boto3.client("s3", region_name=settings.AWS_REGION)
    try:
        response = s3.get_object(Bucket=settings.S3_BUCKET, Key=key)
        return response["Body"].read()
    except s3.exceptions.NoSuchKey:
        raise FileNotFoundError(f"Not found in S3: {key}")
