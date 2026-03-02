"""Pydantic schemas for meeting processor endpoints."""

from pydantic import BaseModel
from typing import Literal, Optional


class ProcessMeetingResponse(BaseModel):
    """Response from POST /process-meeting."""

    project_id: str
    clean_transcript: str
    input_type: Literal["mom_upload", "audio_upload", "live_recording"]
    word_count: int
    storage_uri: str


class MeetingStatus(BaseModel):
    """Response from GET /process-meeting/{project_id}/status."""

    project_id: str
    input_type: str
    word_count: int
    original_filename: Optional[str] = None
    storage_uri: str
    created_at: str
