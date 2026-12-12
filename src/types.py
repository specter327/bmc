from enum import Enum
from dataclasses import dataclass
from .contracts import OperationParameters, OperationResults
from uuid6 import uuid7

class TaskStatus(str, Enum):
	PENDING = "PENDING"
	FINISHED = "FINISHED"
	EXECUTING = "EXECUTING"

@dataclass
class Task:
	task_identification: str
	module_identification: str
	task_status: TaskStatus = TaskStatus.PENDING
	operation_parameters: OperationParameters
	operation_results: OperationResults = None

	@classmethod
	def create(cls, module_identification, operation_parameters) -> "Task":
		return Task(
			task_identification=str(uuid7()),
			module_identification=module_identification,
			operation_parameters=operation_parameters
		)

	# Serializacion -> Almacenamiento y transporte
	def to_dict(self) -> dict: ...
	def to_json(self) -> str: ...

	@classmethod
	def from_dict(cls) -> Task: ...
	
	@classmethod
	def from_json(cls) -> Task: ...

	# Cambio de estado
	def set_executing(self) -> bool: ...
	def set_finished(self, results) -> bool: ...