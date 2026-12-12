from dataclasses import dataclass
from uuid6 import uuid7
import typing
from enum import Enum

@dataclass(frozen=True)
class Identity:
	logical_identification: str

	@classmethod
	def create(cls) -> "Identity":
		return cls(
			logical_identification=str(uuid7())
		)

	def to_dict(self) -> dict: ..
	def to_json(self) -> str: ...

	@classmethod
	def from_dict(self, data: dict) -> typing.Optional[Identity]: ...

	@classmethod
	def from_json(self, data: str) -> typing.Optional[Identity]: ...

class Role(str, Enum):
	ORCHESTRATOR = "ORCHESTRATOR"
	SERVER = "SERVER"

class Entity:
	def __init__(self) -> None:
		self._identity: typing.Optional[Identity] = None
		self._role: typing.Optional[Role] = None

	@property
	def identity(self) -> Identity: return self._identity

	@property
	def role(self) -> Role: return self._role

	def to_dict(self) -> dict: ...
	def to_json(self) -> str: ...

	@classmethod
	def from_dict(self, data: dict) -> Entity: ...

	@classmethod
	def from_json(self, data: str) -> Entity: ... 