"""
POST /process-meeting — accept MOM/transcript, clean, save, return project_id.
GET  /process-meeting/{project_id}/status — check processing status.
"""

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import Optional
from loguru import logger

from app.schemas.meeting import ProcessMeetingResponse, MeetingStatus
from app.services.meeting_service import process_meeting_file, process_meeting_text

router = APIRouter()


@router.post("/process-meeting", response_model=ProcessMeetingResponse)
async def process_meeting(
    mom_file: Optional[UploadFile] = File(None),
    transcript_text: Optional[str] = Form(None),
):
    """
    Process a MOM/transcript and return a structured clean transcript.

    Accepts one of:
    - mom_file: file upload (.txt, .pdf, .docx)
    - transcript_text: raw text string

    Returns: project_id, clean_transcript, input_type, word_count
    """
    if mom_file is None and not transcript_text:
        raise HTTPException(
            status_code=400,
            detail="Provide either mom_file (txt/pdf/docx upload) or transcript_text (string).",
        )

    if mom_file is not None and transcript_text:
        raise HTTPException(
            status_code=400,
            detail="Provide only one of mom_file or transcript_text, not both.",
        )

    if mom_file is not None:
        logger.info(f"Processing file upload: {mom_file.filename}")
        return await process_meeting_file(mom_file)
    else:
        logger.info("Processing raw transcript text")
        return await process_meeting_text(transcript_text)


@router.get("/process-meeting/{project_id}/status", response_model=MeetingStatus)
async def get_meeting_status(project_id: str):
    """
    Check processing status for a project_id.
    Returns metadata from the stored transcript.
    """
    from app.core.storage import read_file
    import json

    try:
        raw = read_file(f"{project_id}/metadata.json")
        metadata = json.loads(raw)
        return MeetingStatus(**metadata)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found.")
    except Exception as e:
        logger.error(f"Error reading metadata for {project_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve project status.")
