from __future__ import annotations

import json
from pathlib import Path
from typing import Optional
from uuid import uuid4

from app.core.config import TASKS_DIR
from app.models.task import TaskRecord, utc_now


class TaskStore:
    def __init__(self, tasks_dir: Path = TASKS_DIR):
        self.tasks_dir = tasks_dir

    def _task_path(self, task_id: str) -> Path:
        return self.tasks_dir / f"{task_id}.json"

    def create(self, input_file_path: str) -> TaskRecord:
        task = TaskRecord(
            task_id=uuid4().hex,
            status="pending",
            stage="queued",
            input_file_path=input_file_path,
            created_at=utc_now(),
            updated_at=utc_now(),
        )
        self.save(task)
        return task

    def save(self, task: TaskRecord) -> TaskRecord:
        task.updated_at = utc_now()
        self._task_path(task.task_id).write_text(
            json.dumps(task.model_dump(mode="json"), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return task

    def load(self, task_id: str) -> Optional[TaskRecord]:
        path = self._task_path(task_id)
        if not path.exists():
            return None
        return TaskRecord.model_validate_json(path.read_text(encoding="utf-8"))


task_store = TaskStore()
