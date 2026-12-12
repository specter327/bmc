from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from enum import Enum
from typing import Optional


@dataclass(frozen=True)
class Identity:
    logical_identification: str

    @classmethod
    def create(cls) -> "Identity":
        return cls(logical_identification=str(uuid.uuid4()))

    def to_dict(self) -> dict:
        return {"logical_identification": self.logical_identification}

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: dict) -> Optional["Identity"]:
        if not isinstance(data, dict):
            return None
        value = data.get("logical_identification")
        if not isinstance(value, str) or not value:
            return None
        return cls(value)

    @classmethod
    def from_json(cls, data: str) -> Optional["Identity"]:
        try:
            return cls.from_dict(json.loads(data))
        except (TypeError, json.JSONDecodeError):
            return None


class Role(str, Enum):
    ORCHESTRATOR = "ORCHESTRATOR"
    SERVER = "SERVER"


class Entity:
    def __init__(self, identity: Optional[Identity] = None, role: Optional[Role] = None) -> None:
        self._identity = identity or Identity.create()
        self._role = Role(role) if role is not None else None

    @property
    def identity(self) -> Identity:
        return self._identity

    @property
    def role(self) -> Optional[Role]:
        return self._role

    def to_dict(self) -> dict:
        return {"identity": self.identity.to_dict(), "role": self.role.value if self.role else None}

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: dict) -> "Entity":
        if not isinstance(data, dict):
            raise ValueError("Entity data must be an object")
        identity = Identity.from_dict(data.get("identity"))
        if identity is None:
            raise ValueError("Invalid entity identity")
        role_value = data.get("role")
        return cls(identity=identity, role=Role(role_value) if role_value else None)

    @classmethod
    def from_json(cls, data: str) -> "Entity":
        try:
            return cls.from_dict(json.loads(data))
        except json.JSONDecodeError as exc:
            raise ValueError("Invalid entity JSON") from exc
