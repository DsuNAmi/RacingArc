from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel

from app.models.geometry import RacingLineData, TrackData


TaskStatus = Literal[
    "pending",
    "validating",
    "preprocessing",
    "rebuilding",
    "analyzing",
    "rendering",
    "completed",
    "failed",
]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class TaskRecord(BaseModel):
    task_id: str
    status: TaskStatus
    stage: str
    input_file_path: str
    normalized_track_path: Optional[str] = None
    racing_line_path: Optional[str] = None
    output_image_path: Optional[str] = None
    output_animation_path: Optional[str] = None
    error_message: Optional[str] = None
    track_data: Optional[TrackData] = None
    racing_line_data: Optional[RacingLineData] = None
    created_at: datetime
    updated_at: datetime
