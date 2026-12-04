"""
Meeting service — orchestrates extraction, cleaning, and storage.
"""

import uuid
import json
import datetime
from loguru import logger
from fastapi import UploadFile, HTTPException

from app.core.config import settings
from app.core.storage import write_file
from app.schemas.meeting import ProcessMeetingResponse
from app.services.file_extractor import extract_text_from_file
from app.services.transcript_cleaner import clean_transcript


def _new_project_id() -> str:
    """Generate project_id: YYYY-MM-DD-{8 hex chars}."""
    return f"{datetime.date.today().strftime('%Y-%m-%d')}-{uuid.uuid4().hex[:8]}"


async def process_meeting_file(mom_file: UploadFile) -> ProcessMeetingResponse:
    """
    Process an uploaded MOM file (txt/pdf/docx).
    Extract text, clean via Claude, save to storage.
    """
    project_id = _new_project_id()
    filename = mom_file.filename or "upload.txt"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "txt"

    # Validate file size
    file_bytes = await mom_file.read()
    size_mb = len(file_bytes) / (1024 * 1024)
    if size_mb > settings.MAX_FILE_SIZE_MB:
        raise HTTPException(
            status_code=413,
            detail=f"File too large ({size_mb:.1f}MB). Maximum: {settings.MAX_FILE_SIZE_MB}MB"
        )

    logger.info(f"[{project_id}] Processing file: {filename} ({size_mb:.2f}MB)")

    # 1. Extract text
    try:
        raw_text = extract_text_from_file(filename, file_bytes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not raw_text.strip():
        raise HTTPException(status_code=422, detail="No text could be extracted from the file.")

    # 2. Save original file
    original_key = f"{project_id}/original-input.{ext}"
    storage_uri = write_file(original_key, file_bytes)

    # 3. Clean via Claude Haiku
    clean_text, llm_log = clean_transcript(raw_text, project_id)

    # 4. Save clean transcript
    transcript_key = f"{project_id}/transcript.md"
    write_file(transcript_key, clean_text)

    # 5. Save LLM log
    if llm_log:
        log_key = f"{project_id}/llm-calls.jsonl"
        write_file(log_key, json.dumps(llm_log) + "\n")

    # 6. Save metadata
    word_count = len(clean_text.split())
    metadata = {
        "project_id": project_id,
        "input_type": "mom_upload",
        "word_count": word_count,
        "original_filename": filename,
        "storage_uri": storage_uri,
        "created_at": datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat() + "Z",
    }
    write_file(f"{project_id}/metadata.json", json.dumps(metadata, indent=2))

    logger.info(f"[{project_id}] Done. {word_count} words. URI: {storage_uri}")

    return ProcessMeetingResponse(
        project_id=project_id,
        clean_transcript=clean_text,
        input_type="mom_upload",
        word_count=word_count,
        storage_uri=f"s3://{settings.S3_BUCKET}/{transcript_key}" if not settings.LOCAL_STORAGE_PATH else f"{settings.LOCAL_STORAGE_PATH}/{transcript_key}",
    )


async def process_meeting_text(transcript_text: str) -> ProcessMeetingResponse:
    """
    Process raw transcript text (pasted directly into request body).
    """
    project_id = _new_project_id()

    if len(transcript_text.strip()) < 50:
        raise HTTPException(status_code=422, detail="Transcript text too short (minimum 50 characters).")

    logger.info(f"[{project_id}] Processing raw text ({len(transcript_text)} chars)")

    # 1. Save original text
    original_key = f"{project_id}/original-input.txt"
    storage_uri = write_file(original_key, transcript_text)

    # 2. Clean via Claude Haiku
    clean_text, llm_log = clean_transcript(transcript_text, project_id)

    # 3. Save clean transcript
    transcript_key = f"{project_id}/transcript.md"
    write_file(transcript_key, clean_text)

    # 4. Save LLM log
    if llm_log:
        write_file(f"{project_id}/llm-calls.jsonl", json.dumps(llm_log) + "\n")

    # 5. Save metadata
    word_count = len(clean_text.split())
    import datetime
    metadata = {
        "project_id": project_id,
        "input_type": "mom_upload",
        "word_count": word_count,
        "original_filename": None,
        "storage_uri": storage_uri,
        "created_at": datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat() + "Z",
    }
    write_file(f"{project_id}/metadata.json", json.dumps(metadata, indent=2))

    logger.info(f"[{project_id}] Done. {word_count} words.")

    return ProcessMeetingResponse(
        project_id=project_id,
        clean_transcript=clean_text,
        input_type="mom_upload",
        word_count=word_count,
        storage_uri=f"{settings.LOCAL_STORAGE_PATH}/{transcript_key}" if settings.LOCAL_STORAGE_PATH else f"s3://{settings.S3_BUCKET}/{transcript_key}",
    )
