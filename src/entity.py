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

class OperativeSystem(str, Enum):
	WINDOWS = "WINDOWS"
	LINUX = "GNU/LINUX"
	TERMUX = "TERMUX"
	MAC = "MACOS"

@dataclass(frozen=True)
class SoftwareProfile:
	operative_system: OperativeSystem
	version: str # Version, edicion, distribucion
	details: str
	hostname: str

@dataclass(frozen=True)
class HardwareProfile:
	ram: int # Total RAM memory
	cpu: typing.Optional[str] = None # CPU information
	gpu: typing.Optional[str] = None # GPU information

@dataclass
class NetworkInterfaceProfile:
	name: str
	local_address: str
	remote_address: str # Direccion visible desde el exterior, tras NAT

@dataclass(frozen=True)
class NetworkProfile:
	interfaces: typing.List[NetworkInterfaceProfile] = []

@dataclass
class Profile:
	software_profile: SoftwareProfile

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