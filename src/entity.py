from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import json
import typing
from uuid import UUID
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
    """Logical UUIDv7 identity and, when provisioned, an Ed25519 public key.

    The public key is represented as its externally agreed textual encoding.
    Key generation, private-key storage and signature verification are outside
    this data model and remain part of the identity subsystem design.
    """
    logical_identification: str
    cryptographic_public_key: typing.Optional[str] = None

    def __post_init__(self) -> None:
        try:
            parsed = UUID(self.logical_identification)
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValueError("logical_identification must be a UUIDv7") from exc
        if parsed.version != 7:
            raise ValueError("logical_identification must be a UUIDv7")
        if self.cryptographic_public_key is not None:
            if not isinstance(self.cryptographic_public_key, str) or not self.cryptographic_public_key.strip():
                raise ValueError("cryptographic_public_key must be a non-empty string when provided")

    @classmethod
    def create(cls, cryptographic_public_key: typing.Optional[str] = None) -> "Identity":
        return cls(
            logical_identification=str(uuid7()),
            cryptographic_public_key=cryptographic_public_key,
        )

    def to_dict(self) -> dict:
        return {
            "logical_identification": self.logical_identification,
            "cryptographic_public_key": self.cryptographic_public_key,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: dict) -> typing.Optional["Identity"]:
        if not isinstance(data, dict):
            return None
        value = data.get("logical_identification")
        public_key = data.get("cryptographic_public_key")
        try:
            return cls(logical_identification=value, cryptographic_public_key=public_key)
        except (ValueError, TypeError):
            return None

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


@dataclass(frozen=True)
class Entity:
    """A BMC entity; identity, profile and role are all mandatory."""
    identity: Identity
    profile: Profile
    role: Role

    def __post_init__(self) -> None:
        if not isinstance(self.identity, Identity):
            raise ValueError("entity identity is required and must be an Identity")
        if not isinstance(self.profile, Profile):
            raise ValueError("entity profile is required and must be a Profile")
        if not isinstance(self.role, Role):
            raise ValueError("entity role must be Role.ORCHESTRATOR or Role.SERVER")

    def to_dict(self) -> dict:
        return {
            "identity": self.identity.to_dict(),
            "role": self.role.value,
            "profile": self.profile.to_dict(),
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: dict) -> "Entity":
        data = _require_mapping(data, "entity")
        try:
            identity = Identity.from_dict(data["identity"])
            if identity is None:
                raise ValueError("identity is invalid")
            role = Role(data["role"])
            profile = Profile.from_dict(data["profile"])
        except KeyError as exc:
            raise ValueError(f"entity is missing required field: {exc.args[0]}") from exc
        except (ValueError, TypeError) as exc:
            raise ValueError(f"entity contains an invalid field: {exc}") from exc
        return cls(identity=identity, role=role, profile=profile)

    @classmethod
    def from_json(cls, data: str) -> "Entity":
        try:
            return cls.from_dict(json.loads(data))
        except json.JSONDecodeError as exc:
            raise ValueError("entity JSON is invalid") from exc
