"""Authoritative metadata-only catalog of BMC capabilities.

CapabilitySource reads declarative JSON manifests and never imports or executes
module code. Execution is deliberately outside this component.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class CapabilitySourceError(ValueError):
    """Raised when a capability manifest or catalog is invalid."""


@dataclass(frozen=True)
class CapabilityModule:
    module_identification: str
    module_version: int
    module_name: str
    module_description: str
    parameters: dict[str, Any]
    results: dict[str, Any]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CapabilityModule":
        if not isinstance(data, dict):
            raise CapabilitySourceError("A module manifest must be an object")
        identification = data.get("module_identification")
        version = data.get("module_version")
        name = data.get("module_name")
        description = data.get("module_description")
        parameters = data.get("parameters")
        results = data.get("results")

        if not isinstance(identification, str) or not identification.strip():
            raise CapabilitySourceError("module_identification must be a non-empty string")
        if isinstance(version, bool) or not isinstance(version, int) or version < 1:
            raise CapabilitySourceError("module_version must be a positive integer")
        if not isinstance(name, str) or not name.strip():
            raise CapabilitySourceError("module_name must be a non-empty string")
        if not isinstance(description, str):
            raise CapabilitySourceError("module_description must be a string")
        if not isinstance(parameters, dict):
            raise CapabilitySourceError("parameters must be an object")
        if not isinstance(results, dict):
            raise CapabilitySourceError("results must be an object")

        return cls(identification, version, name, description, parameters, results)

    def to_dict(self) -> dict[str, Any]:
        return {
            "module_identification": self.module_identification,
            "module_version": self.module_version,
            "module_name": self.module_name,
            "module_description": self.module_description,
            "parameters": self.parameters,
            "results": self.results,
        }


class CapabilitySource:
    """Expose only the highest declared version for each module identity.

    Manifests are JSON files named module.json below repository_path.
    """

    def __init__(self, repository_path: str | Path):
        self.repository_path = Path(repository_path)
        self._modules: dict[str, CapabilityModule] = {}

    @property
    def modules(self) -> tuple[CapabilityModule, ...]:
        return tuple(sorted(self._modules.values(),
                            key=lambda item: item.module_identification))

    def load(self) -> tuple[CapabilityModule, ...]:
        if not self.repository_path.exists():
            raise CapabilitySourceError(
                f"Capability repository does not exist: {self.repository_path}"
            )
        if not self.repository_path.is_dir():
            raise CapabilitySourceError("Capability repository path must be a directory")

        candidates: dict[str, CapabilityModule] = {}
        for manifest_path in sorted(self.repository_path.rglob("module.json")):
            try:
                raw = json.loads(manifest_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise CapabilitySourceError(
                    f"Cannot read manifest {manifest_path}: {exc}"
                ) from exc

            module = CapabilityModule.from_dict(raw)
            current = candidates.get(module.module_identification)
            if current is None or module.module_version > current.module_version:
                candidates[module.module_identification] = module
            elif module.module_version == current.module_version:
                raise CapabilitySourceError(
                    "Duplicate module identity and version: "
                    f"{module.module_identification} v{module.module_version}"
                )

        self._modules = candidates
        return self.modules

    def get(self, module_identification: str) -> CapabilityModule | None:
        return self._modules.get(module_identification)

    def is_compatible(self, module_identification: str, module_version: int) -> bool:
        authoritative = self.get(module_identification)
        return (
            authoritative is not None
            and isinstance(module_version, int)
            and not isinstance(module_version, bool)
            and authoritative.module_version == module_version
        )

    def describe(self) -> list[dict[str, Any]]:
        return [module.to_dict() for module in self.modules]
