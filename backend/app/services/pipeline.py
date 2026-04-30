from __future__ import annotations

import shutil
from pathlib import Path

from fastapi import UploadFile

from app.algorithms.detection.track_detection import detect_track
from app.algorithms.normalization.track_normalizer import build_track_data
from app.algorithms.racing_line.line_optimizer import generate_racing_line
from app.algorithms.rendering.renderer import render_animation, render_normalized_track, render_static_result
from app.algorithms.validation.image_validation import ValidationError, validate_image_file
from app.core.config import OUTPUTS_DIR, UPLOADS_DIR
from app.models.task import TaskRecord
from app.services.task_store import task_store


def save_upload(upload: UploadFile, task_id: str) -> Path:
    suffix = Path(upload.filename or "upload.png").suffix.lower() or ".png"
    destination = UPLOADS_DIR / f"{task_id}{suffix}"
    with destination.open("wb") as buffer:
        shutil.copyfileobj(upload.file, buffer)
    return destination


def run_pipeline(task_id: str) -> None:
    task = task_store.load(task_id)
    if task is None:
        return

    try:
        _update(task, "validating", "reading input image")
        validated = validate_image_file(Path(task.input_file_path))

        _update(task, "preprocessing", "extracting track boundaries")
        detection = detect_track(validated)

        _update(task, "rebuilding", "normalizing track geometry")
        track_data = build_track_data(
            task_id=task.task_id,
            outer_boundary=detection.outer_boundary,
            inner_boundary=detection.inner_boundary,
            start_point=detection.start_point,
            direction=detection.direction,
            arrow_angle_degrees=detection.arrow_angle_degrees,
        )
        task.track_data = track_data

        _update(task, "analyzing", "generating theoretical racing line")
        racing_line = generate_racing_line(track_data)
        task.racing_line_data = racing_line

        _update(task, "rendering", "exporting normalized map and result artifacts")
        output_dir = OUTPUTS_DIR / task.task_id
        output_dir.mkdir(parents=True, exist_ok=True)

        normalized_path = render_normalized_track(track_data, output_dir / "normalized_track.png")
        static_path = render_static_result(track_data, racing_line, output_dir / "theoretical_racing_line.png")
        animation_path = render_animation(track_data, racing_line, output_dir / "theoretical_racing_line.gif")

        task.normalized_track_path = str(normalized_path)
        task.racing_line_path = str(static_path)
        task.output_image_path = str(static_path)
        task.output_animation_path = str(animation_path)
        _update(task, "completed", "analysis completed")
    except ValidationError as exc:
        task.error_message = str(exc)
        _update(task, "failed", "validation failed")
    except Exception as exc:  # pragma: no cover - fallback for unexpected runtime errors
        task.error_message = f"分析过程中发生未预期错误: {exc}"
        _update(task, "failed", "processing failed")


def _update(task: TaskRecord, status: str, stage: str) -> None:
    task.status = status
    task.stage = stage
    task_store.save(task)
