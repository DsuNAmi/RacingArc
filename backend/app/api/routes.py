from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile, status

from app.models.task import TaskRecord
from app.schemas.task import ResultResponse, TaskCreatedResponse, TaskResponse
from app.services.pipeline import run_pipeline, save_upload
from app.services.task_store import task_store


router = APIRouter(prefix="/tasks", tags=["tasks"])


def _artifact_url(path: Optional[str]) -> Optional[str]:
    if not path:
        return None
    file_path = Path(path)
    anchor = file_path.parts.index("data")
    relative = "/".join(file_path.parts[anchor + 1 :])
    return f"/artifacts/{relative}"


def _to_response(task: TaskRecord) -> TaskResponse:
    return TaskResponse(
        task_id=task.task_id,
        status=task.status,
        stage=task.stage,
        error_message=task.error_message,
        normalized_track_url=_artifact_url(task.normalized_track_path),
        racing_line_url=_artifact_url(task.racing_line_path),
        output_image_url=_artifact_url(task.output_image_path),
        output_animation_url=_artifact_url(task.output_animation_path),
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


@router.post("", response_model=TaskCreatedResponse, status_code=status.HTTP_202_ACCEPTED)
async def create_task(background_tasks: BackgroundTasks, file: UploadFile = File(...)) -> TaskCreatedResponse:
    seed_task = task_store.create(input_file_path="")
    saved_path = save_upload(file, seed_task.task_id)
    seed_task.input_file_path = str(saved_path)
    task_store.save(seed_task)
    background_tasks.add_task(run_pipeline, seed_task.task_id)
    return TaskCreatedResponse(task_id=seed_task.task_id, status=seed_task.status)


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str) -> TaskResponse:
    task = task_store.load(task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return _to_response(task)


@router.get("/{task_id}/result", response_model=ResultResponse)
async def get_result(task_id: str) -> ResultResponse:
    task = task_store.load(task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return ResultResponse(
        task_id=task.task_id,
        status=task.status,
        image_url=_artifact_url(task.output_image_path),
        animation_url=_artifact_url(task.output_animation_path),
    )
