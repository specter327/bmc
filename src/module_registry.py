"""Dynamic discovery and authoritative version selection for BMC modules."""

from __future__ import annotations

import importlib
import inspect
import pkgutil
from typing import Dict, Optional

from .contracts import ModuleContract


class ModuleRegistry:
    """Loads module implementations from the trusted src.modules package.

    If multiple implementations expose the same identification, only the
    highest numeric version is retained. Duplicate implementations at the
    same identification and version are rejected as ambiguous.
    """

    def __init__(self, package_name: str = "src.modules") -> None:
        self.package_name = package_name
        self._modules: Dict[str, ModuleContract] = {}

    def discover(self) -> dict[str, ModuleContract]:
        package = importlib.import_module(self.package_name)
        candidates: dict[str, ModuleContract] = {}

        for item in pkgutil.iter_modules(package.__path__):
            if item.name.startswith("_"):
                continue
            imported = importlib.import_module(f"{self.package_name}.{item.name}")
            for _, implementation in inspect.getmembers(imported, inspect.isclass):
                if implementation is ModuleContract or not issubclass(implementation, ModuleContract):
                    continue
                if inspect.isabstract(implementation):
                    continue
                module = implementation()
                self._validate_definition(module)
                current = candidates.get(module.module_identification)
                if current is None or module.module_version > current.module_version:
                    candidates[module.module_identification] = module
                elif module.module_version == current.module_version:
                    raise RuntimeError(
                        "Duplicate module implementation for "
                        f"{module.module_identification}@{module.module_version}"
                    )

        self._modules = candidates
        return dict(self._modules)

    @staticmethod
    def _validate_definition(module: ModuleContract) -> None:
        if not isinstance(module.module_identification, str) or not module.module_identification.strip():
            raise ValueError("module_identification must be a non-empty string")
        if type(module.module_version) is not int or module.module_version < 1:
            raise ValueError("module_version must be a positive integer")
        if not isinstance(module.module_name, str) or not module.module_name.strip():
            raise ValueError("module_name must be a non-empty string")
        if not isinstance(module.module_description, str) or not module.module_description.strip():
            raise ValueError("module_description must be a non-empty string")

    def exists_module(self, module_identification: str) -> bool:
        return module_identification in self._modules

    def get_module(self, module_identification: str) -> Optional[ModuleContract]:
        return self._modules.get(module_identification)

    def list_modules(self) -> list[ModuleContract]:
        return list(self._modules.values())

    def describe(self) -> list[dict]:
        return [module.describe() for module in self._modules.values()]
