from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel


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


class TaskCreatedResponse(BaseModel):
    task_id: str
    status: TaskStatus


class TaskResponse(BaseModel):
    task_id: str
    status: TaskStatus
    stage: str
    error_message: Optional[str]
    normalized_track_url: Optional[str]
    racing_line_url: Optional[str]
    output_image_url: Optional[str]
    output_animation_url: Optional[str]
    created_at: datetime
    updated_at: datetime


class ResultResponse(BaseModel):
    task_id: str
    status: TaskStatus
    image_url: Optional[str]
    animation_url: Optional[str]
