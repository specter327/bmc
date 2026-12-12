from __future__ import annotations

import threading
from typing import Dict, Optional

from .module_registry import ModuleRegistry
from .types import Task, TaskStatus


class TaskRegistry:
    def __init__(self, modules: ModuleRegistry) -> None:
        self._modules = modules
        self._tasks: Dict[str, Task] = {}
        self._lock = threading.Lock()

    def create_task(self, module_identification: str, module_version: int,
                    operation_parameters: dict) -> str | bool:
        module = self._modules.get_module(module_identification)
        if module is None or module.module_version != module_version:
            return False
        if not module.verify_parameters(operation_parameters):
            return False
        task = Task.create(module_identification, module_version, operation_parameters)
        with self._lock:
            self._tasks[task.task_identification] = task
        return task.task_identification

    def exists_task(self, task_identification: str) -> bool:
        with self._lock:
            return task_identification in self._tasks

    def get_task(self, task_identification: str) -> Optional[Task]:
        with self._lock:
            return self._tasks.get(task_identification)

    def list_tasks(self) -> list[Task]:
        with self._lock:
            return list(self._tasks.values())

    def claim_task(self, module_identification: str, module_version: int) -> Optional[Task]:
        with self._lock:
            for task in self._tasks.values():
                if (
                    task.task_status is TaskStatus.PENDING
                    and task.module_identification == module_identification
                    and task.module_version == module_version
                    and task.set_executing()
                ):
                    return task
        return None
