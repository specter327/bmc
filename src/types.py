"""Domain models for individual tasks and campaigns."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import json
from typing import Any, Optional
from uuid6 import uuid7


class TaskStatus(str, Enum):
    PENDING = "PENDING"
    EXECUTING = "EXECUTING"
    FINISHED = "FINISHED"
    FAILED = "FAILED"


@dataclass
class Task:
    """One operation request, optionally correlated with a campaign."""
    task_identification: str
    module_identification: str
    module_version: int
    operation_parameters: Any
    campaign_identification: Optional[str] = None
    task_status: TaskStatus = TaskStatus.PENDING
    operation_results: Any = None
    error: Optional[str] = None

    def __post_init__(self) -> None:
        if not isinstance(self.task_identification, str) or not self.task_identification.strip():
            raise ValueError("task_identification must be a non-empty string")
        if not isinstance(self.module_identification, str) or not self.module_identification.strip():
            raise ValueError("module_identification must be a non-empty string")
        if type(self.module_version) is not int or self.module_version < 1:
            raise ValueError("module_version must be a positive integer")
        if self.campaign_identification is not None and (
            not isinstance(self.campaign_identification, str)
            or not self.campaign_identification.strip()
        ):
            raise ValueError("campaign_identification must be a non-empty string or None")
        if not isinstance(self.task_status, TaskStatus):
            try:
                self.task_status = TaskStatus(self.task_status)
            except (ValueError, TypeError) as exc:
                raise ValueError("task_status is unsupported") from exc
        if self.error is not None and not isinstance(self.error, str):
            raise ValueError("error must be a string or None")

    @classmethod
    def create(
        cls,
        module_identification: str,
        module_version: int,
        operation_parameters: Any,
        campaign_identification: Optional[str] = None,
    ) -> "Task":
        return cls(
            task_identification=str(uuid7()),
            module_identification=module_identification,
            module_version=module_version,
            operation_parameters=operation_parameters,
            campaign_identification=campaign_identification,
        )

    def to_dict(self) -> dict:
        return {
            "task_identification": self.task_identification,
            "campaign_identification": self.campaign_identification,
            "module_identification": self.module_identification,
            "module_version": self.module_version,
            "operation_parameters": self.operation_parameters,
            "operation_results": self.operation_results,
            "task_status": self.task_status.value,
            "error": self.error,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        if not isinstance(data, dict):
            raise ValueError("task must be an object")
        required = (
            "task_identification",
            "module_identification",
            "module_version",
            "operation_parameters",
        )
        missing = [key for key in required if key not in data]
        if missing:
            raise ValueError(f"task is missing required fields: {', '.join(missing)}")
        try:
            return cls(
                task_identification=data["task_identification"],
                campaign_identification=data.get("campaign_identification"),
                module_identification=data["module_identification"],
                module_version=data["module_version"],
                operation_parameters=data["operation_parameters"],
                operation_results=data.get("operation_results"),
                task_status=TaskStatus(data.get("task_status", TaskStatus.PENDING.value)),
                error=data.get("error"),
            )
        except (TypeError, ValueError) as exc:
            raise ValueError(f"task contains an invalid field: {exc}") from exc

    @classmethod
    def from_json(cls, data: str) -> "Task":
        try:
            return cls.from_dict(json.loads(data))
        except json.JSONDecodeError as exc:
            raise ValueError("task JSON is invalid") from exc

    def set_executing(self) -> bool:
        if self.task_status is not TaskStatus.PENDING:
            return False
        self.task_status = TaskStatus.EXECUTING
        return True

    def set_finished(self, results: Any) -> bool:
        if self.task_status is not TaskStatus.EXECUTING:
            return False
        self.operation_results = results
        self.error = None
        self.task_status = TaskStatus.FINISHED
        return True

    def set_failed(self, error: str) -> bool:
        if self.task_status is not TaskStatus.EXECUTING:
            return False
        if not isinstance(error, str) or not error.strip():
            raise ValueError("error must be a non-empty string")
        self.error = error
        self.task_status = TaskStatus.FAILED
        return True


@dataclass
class Campaign:
    """A named logical grouping of individually executable tasks."""
    campaign_identification: str
    name: str
    description: str
    tasks: list[Task] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not isinstance(self.campaign_identification, str) or not self.campaign_identification.strip():
            raise ValueError("campaign_identification must be a non-empty string")
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("campaign name must be a non-empty string")
        if not isinstance(self.description, str):
            raise ValueError("campaign description must be a string")
        if not isinstance(self.tasks, list) or not all(isinstance(task, Task) for task in self.tasks):
            raise ValueError("campaign tasks must be a list of Task instances")
        for task in self.tasks:
            if task.campaign_identification != self.campaign_identification:
                raise ValueError("every campaign task must reference this campaign")

    @classmethod
    def create(cls, name: str, description: str) -> "Campaign":
        return cls(
            campaign_identification=str(uuid7()),
            name=name,
            description=description,
        )

    def add_task(self, task: Task) -> None:
        if not isinstance(task, Task):
            raise TypeError("campaign accepts Task instances only")
        if task.campaign_identification not in (None, self.campaign_identification):
            raise ValueError("task already references a different campaign")
        if any(item.task_identification == task.task_identification for item in self.tasks):
            raise ValueError("task is already present in this campaign")
        task.campaign_identification = self.campaign_identification
        self.tasks.append(task)

    def to_dict(self) -> dict:
        return {
            "campaign_identification": self.campaign_identification,
            "name": self.name,
            "description": self.description,
            "tasks": [task.to_dict() for task in self.tasks],
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: dict) -> "Campaign":
        if not isinstance(data, dict):
            raise ValueError("campaign must be an object")
        required = ("campaign_identification", "name", "description", "tasks")
        missing = [key for key in required if key not in data]
        if missing:
            raise ValueError(f"campaign is missing required fields: {', '.join(missing)}")
        if not isinstance(data["tasks"], list):
            raise ValueError("campaign tasks must be a list")
        try:
            tasks = [Task.from_dict(item) for item in data["tasks"]]
            return cls(
                campaign_identification=data["campaign_identification"],
                name=data["name"],
                description=data["description"],
                tasks=tasks,
            )
        except (TypeError, ValueError) as exc:
            raise ValueError(f"campaign contains an invalid field: {exc}") from exc

    @classmethod
    def from_json(cls, data: str) -> "Campaign":
        try:
            return cls.from_dict(json.loads(data))
        except json.JSONDecodeError as exc:
            raise ValueError("campaign JSON is invalid") from exc
