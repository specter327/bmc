from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from .contracts import OperationParameters, OperationResults


class TaskStatus(str, Enum):
    PENDING = "PENDING"
    EXECUTING = "EXECUTING"
    FINISHED = "FINISHED"
    FAILED = "FAILED"


@dataclass
class Task:
    task_identification: str
    module_identification: str
    module_version: int
    operation_parameters: OperationParameters
    task_status: TaskStatus = TaskStatus.PENDING
    operation_results: Optional[OperationResults] = None

    @classmethod
    def create(cls, module_identification: str, module_version: int,
               operation_parameters: dict) -> "Task":
        return cls(
            task_identification=str(uuid.uuid4()),
            module_identification=module_identification,
            module_version=module_version,
            operation_parameters=OperationParameters(operation_parameters),
        )

    def to_dict(self) -> dict:
        return {
            "task_identification": self.task_identification,
            "module_identification": self.module_identification,
            "module_version": self.module_version,
            "task_status": self.task_status.value,
            "operation_parameters": dict(self.operation_parameters),
            "operation_results": dict(self.operation_results) if self.operation_results is not None else None,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        return cls(
            task_identification=data["task_identification"],
            module_identification=data["module_identification"],
            module_version=data["module_version"],
            operation_parameters=OperationParameters(data["operation_parameters"]),
            task_status=TaskStatus(data.get("task_status", TaskStatus.PENDING.value)),
            operation_results=OperationResults(data["operation_results"])
            if data.get("operation_results") is not None else None,
        )

    @classmethod
    def from_json(cls, data: str) -> "Task":
        return cls.from_dict(json.loads(data))

    def set_executing(self) -> bool:
        if self.task_status is not TaskStatus.PENDING:
            return False
        self.task_status = TaskStatus.EXECUTING
        return True

    def set_finished(self, results: dict) -> bool:
        if self.task_status is not TaskStatus.EXECUTING:
            return False
        self.operation_results = OperationResults(results)
        self.task_status = TaskStatus.FINISHED
        return True
