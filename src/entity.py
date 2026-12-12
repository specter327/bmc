from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import json
import typing
from uuid6 import uuid7


def _require_mapping(data: object, name: str) -> dict:
    if not isinstance(data, dict):
        raise ValueError(f"{name} must be an object")
    return data


def _require_string(data: dict, key: str, *, default: typing.Optional[str] = None,
                    allow_empty: bool = True) -> str:
    value = data.get(key, default)
    if not isinstance(value, str):
        raise ValueError(f"{key} must be a string")
    if not allow_empty and not value.strip():
        raise ValueError(f"{key} must not be empty")
    return value


@dataclass(frozen=True)
class Identity:
    logical_identification: str

    @classmethod
    def create(cls) -> "Identity":
        return cls(logical_identification=str(uuid7()))

    def to_dict(self) -> dict:
        return {"logical_identification": self.logical_identification}

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: dict) -> typing.Optional["Identity"]:
        if not isinstance(data, dict):
            return None
        value = data.get("logical_identification")
        if not isinstance(value, str) or not value.strip():
            return None
        return cls(logical_identification=value)

    @classmethod
    def from_json(cls, data: str) -> typing.Optional["Identity"]:
        try:
            return cls.from_dict(json.loads(data))
        except (TypeError, json.JSONDecodeError):
            return None


class OperativeSystem(str, Enum):
    WINDOWS = "WINDOWS"
    LINUX = "GNU/LINUX"
    TERMUX = "TERMUX"
    MAC = "MACOS"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class SoftwareProfile:
    operative_system: OperativeSystem
    version: str
    details: str
    hostname: str

    def to_dict(self) -> dict:
        return {
            "operative_system": self.operative_system.value,
            "version": self.version,
            "details": self.details,
            "hostname": self.hostname,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SoftwareProfile":
        data = _require_mapping(data, "software_profile")
        try:
            operative_system = OperativeSystem(data["operative_system"])
        except (KeyError, ValueError, TypeError) as exc:
            raise ValueError("operative_system is missing or unsupported") from exc
        return cls(
            operative_system=operative_system,
            version=_require_string(data, "version", default=""),
            details=_require_string(data, "details", default=""),
            hostname=_require_string(data, "hostname", default=""),
        )


@dataclass(frozen=True)
class HardwareProfile:
    ram_bytes: typing.Union[int, str]
    cpu: str = "UNKNOWN"
    gpu: str = "UNKNOWN"

    def to_dict(self) -> dict:
        return {"ram_bytes": self.ram_bytes, "cpu": self.cpu, "gpu": self.gpu}

    @classmethod
    def from_dict(cls, data: dict) -> "HardwareProfile":
        data = _require_mapping(data, "hardware_profile")
        ram = data.get("ram_bytes")
        if ram != "UNKNOWN" and (type(ram) is not int or ram < 0):
            raise ValueError("ram_bytes must be a non-negative integer or UNKNOWN")
        return cls(
            ram_bytes=ram,
            cpu=_require_string(data, "cpu", default="UNKNOWN"),
            gpu=_require_string(data, "gpu", default="UNKNOWN"),
        )


@dataclass(frozen=True)
class NetworkInterfaceProfile:
    name: str
    addresses: typing.List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"name": self.name, "addresses": list(self.addresses)}

    @classmethod
    def from_dict(cls, data: dict) -> "NetworkInterfaceProfile":
        data = _require_mapping(data, "network_interface")
        name = _require_string(data, "name", allow_empty=False)
        addresses = data.get("addresses", [])
        if not isinstance(addresses, list) or not all(isinstance(x, str) for x in addresses):
            raise ValueError("interface addresses must be a list of strings")
        return cls(name=name, addresses=list(addresses))


@dataclass(frozen=True)
class NetworkProfile:
    interfaces: typing.List[NetworkInterfaceProfile] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"interfaces": [item.to_dict() for item in self.interfaces]}

    @classmethod
    def from_dict(cls, data: dict) -> "NetworkProfile":
        data = _require_mapping(data, "network_profile")
        interfaces = data.get("interfaces", [])
        if not isinstance(interfaces, list):
            raise ValueError("interfaces must be a list")
        return cls(interfaces=[NetworkInterfaceProfile.from_dict(x) for x in interfaces])


@dataclass(frozen=True)
class Profile:
    software_profile: SoftwareProfile
    hardware_profile: HardwareProfile
    network_profile: NetworkProfile

    def to_dict(self) -> dict:
        return {
            "software_profile": self.software_profile.to_dict(),
            "hardware_profile": self.hardware_profile.to_dict(),
            "network_profile": self.network_profile.to_dict(),
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: dict) -> "Profile":
        data = _require_mapping(data, "profile")
        try:
            return cls(
                software_profile=SoftwareProfile.from_dict(data["software_profile"]),
                hardware_profile=HardwareProfile.from_dict(data["hardware_profile"]),
                network_profile=NetworkProfile.from_dict(data["network_profile"]),
            )
        except KeyError as exc:
            raise ValueError(f"profile is missing required section: {exc.args[0]}") from exc

    @classmethod
    def from_json(cls, data: str) -> "Profile":
        try:
            return cls.from_dict(json.loads(data))
        except json.JSONDecodeError as exc:
            raise ValueError("profile JSON is invalid") from exc


class Role(str, Enum):
    ORCHESTRATOR = "ORCHESTRATOR"
    SERVER = "SERVER"


class Entity:
    def __init__(
        self,
        identity: typing.Optional[Identity] = None,
        role: typing.Optional[Role] = None,
        profile: typing.Optional[Profile] = None,
    ) -> None:
        self._identity = identity
        self._role = role
        self._profile = profile

    @property
    def identity(self) -> typing.Optional[Identity]:
        return self._identity

    @property
    def role(self) -> typing.Optional[Role]:
        return self._role

    @property
    def profile(self) -> typing.Optional[Profile]:
        return self._profile

    def to_dict(self) -> dict:
        return {
            "identity": self._identity.to_dict() if self._identity else None,
            "role": self._role.value if self._role else None,
            "profile": self._profile.to_dict() if self._profile else None,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: dict) -> "Entity":
        data = _require_mapping(data, "entity")
        identity_data = data.get("identity")
        profile_data = data.get("profile")
        role_data = data.get("role")

        identity = None
        if identity_data is not None:
            identity = Identity.from_dict(identity_data)
            if identity is None:
                raise ValueError("identity is invalid")

        try:
            role = Role(role_data) if role_data is not None else None
        except (ValueError, TypeError) as exc:
            raise ValueError("role is unsupported") from exc

        profile = Profile.from_dict(profile_data) if profile_data is not None else None
        return cls(identity=identity, role=role, profile=profile)

    @classmethod
    def from_json(cls, data: str) -> "Entity":
        try:
            return cls.from_dict(json.loads(data))
        except json.JSONDecodeError as exc:
            raise ValueError("entity JSON is invalid") from exc
