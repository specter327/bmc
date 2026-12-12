from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import json
import typing
from uuid6 import uuid7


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
        return cls(
            operative_system=OperativeSystem(data["operative_system"]),
            version=str(data.get("version", "")),
            details=str(data.get("details", "")),
            hostname=str(data.get("hostname", "")),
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
        ram = data.get("ram_bytes")
        if ram != "UNKNOWN" and (type(ram) is not int or ram < 0):
            raise ValueError("ram_bytes must be a non-negative integer or UNKNOWN")
        return cls(ram_bytes=ram, cpu=data.get("cpu", "UNKNOWN"), gpu=data.get("gpu", "UNKNOWN"))


@dataclass(frozen=True)
class NetworkInterfaceProfile:
    name: str
    addresses: typing.List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"name": self.name, "addresses": list(self.addresses)}

    @classmethod
    def from_dict(cls, data: dict) -> "NetworkInterfaceProfile":
        addresses = data.get("addresses", [])
        if not isinstance(addresses, list) or not all(isinstance(x, str) for x in addresses):
            raise ValueError("interface addresses must be a list of strings")
        return cls(name=str(data["name"]), addresses=addresses)


@dataclass(frozen=True)
class NetworkProfile:
    interfaces: typing.List[NetworkInterfaceProfile] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"interfaces": [item.to_dict() for item in self.interfaces]}

    @classmethod
    def from_dict(cls, data: dict) -> "NetworkProfile":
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

    @classmethod
    def from_dict(cls, data: dict) -> "Profile":
        return cls(
            software_profile=SoftwareProfile.from_dict(data["software_profile"]),
            hardware_profile=HardwareProfile.from_dict(data["hardware_profile"]),
            network_profile=NetworkProfile.from_dict(data["network_profile"]),
        )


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
        if not isinstance(data, dict):
            raise ValueError("entity data must be an object")
        identity_data = data.get("identity")
        profile_data = data.get("profile")
        role_data = data.get("role")
        return cls(
            identity=Identity.from_dict(identity_data) if identity_data else None,
            role=Role(role_data) if role_data else None,
            profile=Profile.from_dict(profile_data) if profile_data else None,
        )

    @classmethod
    def from_json(cls, data: str) -> "Entity":
        return cls.from_dict(json.loads(data))
