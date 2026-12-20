"""Dynamic discovery and DataValue validation of BMC capabilities.

Capability modules are imported through Python's import machinery. Importing a
module executes its top-level code; only trusted, installed module sources
should be included in the configured capability directory.
"""
from __future__ import annotations

import hashlib
import importlib.machinery
import importlib.util
import inspect
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType, MappingProxyType
from typing import Any, Mapping

from datavalue import ComplexData, PrimitiveData
from datavalue.exceptions import DataValueException

from .module_contract import ModuleContract


class CapabilitySourceError(ValueError):
    """Raised when a capability declaration or catalog is invalid."""


def _freeze(value: Any) -> Any:
    if isinstance(value, dict):
        return MappingProxyType({key: _freeze(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(item) for item in value)
    return value


def _thaw(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: _thaw(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_thaw(item) for item in value]
    return value


def _restore_schema(declaration: Mapping[str, Any], label: str):
    """Restore a DataValue schema through its supported deserializers."""
    schema_type = declaration.get("__type__")
    try:
        if schema_type == "PrimitiveData":
            schema = PrimitiveData.from_dict(_thaw(declaration))
        elif schema_type == "ComplexData":
            schema = ComplexData.from_dict(_thaw(declaration))
        else:
            raise CapabilitySourceError(
                f"{label} must be a serialized PrimitiveData or ComplexData schema"
            )
    except CapabilitySourceError:
        raise
    except (KeyError, TypeError, ValueError, DataValueException) as exc:
        raise CapabilitySourceError(f"Invalid DataValue schema for {label}: {exc}") from exc

    if schema.data_class is not True:
        raise CapabilitySourceError(
            f"DataValue schema for {label} must declare data_class=True"
        )
    return schema


def _validate_schema(schema, value: Any) -> bool:
    if (
        isinstance(schema, ComplexData)
        and schema.data_type is dict
        and isinstance(schema.possible_values, dict)
    ):
        if not isinstance(value, dict) or set(value) != set(schema.possible_values):
            return False
    try:
        return bool(schema.validate(value))
    except (DataValueException, TypeError, ValueError):
        return False


@dataclass(frozen=True)
class CapabilityModule:
    module_identification: str
    module_version: int
    module_name: str
    module_description: str
    parameters: Mapping[str, Any]
    results: Mapping[str, Any]
    source_path: str

    @classmethod
    def from_declaration(
        cls, declaration: Any, source_path: str
    ) -> "CapabilityModule":
        if not isinstance(declaration, dict):
            raise CapabilitySourceError(
                f"CAPABILITY in {source_path} must be a dictionary"
            )

        required = (
            "module_identification",
            "module_version",
            "module_name",
            "module_description",
            "parameters",
            "results",
        )
        missing = [key for key in required if key not in declaration]
        if missing:
            raise CapabilitySourceError(
                f"CAPABILITY in {source_path} is missing: {', '.join(missing)}"
            )

        identification = declaration["module_identification"]
        version = declaration["module_version"]
        name = declaration["module_name"]
        description = declaration["module_description"]
        parameters = declaration["parameters"]
        results = declaration["results"]

        if not isinstance(identification, str) or not identification.strip():
            raise CapabilitySourceError(
                f"module_identification in {source_path} must be a non-empty string"
            )
        if isinstance(version, bool) or not isinstance(version, int) or version < 1:
            raise CapabilitySourceError(
                f"module_version in {source_path} must be a positive integer"
            )
        if not isinstance(name, str) or not name.strip():
            raise CapabilitySourceError(
                f"module_name in {source_path} must be a non-empty string"
            )
        if not isinstance(description, str):
            raise CapabilitySourceError(
                f"module_description in {source_path} must be a string"
            )
        if not isinstance(parameters, dict) or not isinstance(results, dict):
            raise CapabilitySourceError(
                f"parameters and results in {source_path} must be serialized DataValue schemas"
            )

        _restore_schema(parameters, f"{source_path}:parameters")
        _restore_schema(results, f"{source_path}:results")

        return cls(
            module_identification=identification,
            module_version=version,
            module_name=name,
            module_description=description,
            parameters=_freeze(parameters),
            results=_freeze(results),
            source_path=source_path,
        )

    @property
    def parameters_schema(self):
        return _restore_schema(self.parameters, "parameters")

    @property
    def results_schema(self):
        return _restore_schema(self.results, "results")

    def validate_parameters(self, value: Any) -> bool:
        return _validate_schema(self.parameters_schema, value)

    def validate_results(self, value: Any) -> bool:
        return _validate_schema(self.results_schema, value)

    def to_dict(self) -> dict[str, Any]:
        return {
            "module_identification": self.module_identification,
            "module_version": self.module_version,
            "module_name": self.module_name,
            "module_description": self.module_description,
            "parameters": _thaw(self.parameters),
            "results": _thaw(self.results),
            "source_path": self.source_path,
        }


class CapabilitySource:
    """Build the authoritative catalog by importing installed Python modules.

    Capability classes must inherit from BMC's canonical ModuleContract and
    declare CAPABILITY directly on the class. Each source file is imported
    under a package namespace rooted at repository_path, so package-relative
    imports work. Successfully imported modules are cached in sys.modules;
    a process restart is required to load changed module source.
    """

    def __init__(self, repository_path: str | Path):
        self.repository_path = Path(repository_path).resolve()
        digest = hashlib.sha256(str(self.repository_path).encode("utf-8")).hexdigest()[:16]
        self._package_name = f"_bmc_capability_repo_{digest}"
        self._modules: dict[str, CapabilityModule] = {}

    @property
    def modules(self) -> tuple[CapabilityModule, ...]:
        return tuple(
            sorted(self._modules.values(), key=lambda item: item.module_identification)
        )

    @staticmethod
    def _is_module_contract(module_class: type) -> bool:
        return (
            module_class is not ModuleContract
            and issubclass(module_class, ModuleContract)
        )

    def _ensure_package(self, package_path: Path, newly_loaded: list[str]) -> str:
        relative = package_path.relative_to(self.repository_path)
        package_parts = relative.parts
        package_name = self._package_name
        current_path = self.repository_path

        if package_name not in sys.modules:
            root_initializer = self.repository_path / "__init__.py"
            if root_initializer.is_file():
                root_spec = importlib.util.spec_from_file_location(
                    package_name,
                    root_initializer,
                    submodule_search_locations=[str(self.repository_path)],
                )
                if root_spec is None or root_spec.loader is None:
                    raise CapabilitySourceError(
                        f"Cannot create package import specification for {root_initializer}"
                    )
                root_package = importlib.util.module_from_spec(root_spec)
                sys.modules[package_name] = root_package
                newly_loaded.append(package_name)
                try:
                    root_spec.loader.exec_module(root_package)
                except Exception as exc:
                    sys.modules.pop(package_name, None)
                    newly_loaded.remove(package_name)
                    raise CapabilitySourceError(
                        f"Failed to import capability package {root_initializer}: {exc}"
                    ) from exc
            else:
                root_package = ModuleType(package_name)
                root_package.__package__ = package_name
                root_package.__path__ = [str(self.repository_path)]
                root_package.__file__ = None
                root_package.__spec__ = importlib.machinery.ModuleSpec(
                    package_name, loader=None, is_package=True
                )
                root_package.__spec__.submodule_search_locations = [
                    str(self.repository_path)
                ]
                sys.modules[package_name] = root_package
                newly_loaded.append(package_name)

        for part in package_parts:
            package_name = f"{package_name}.{part}"
            current_path = current_path / part
            if package_name in sys.modules:
                continue

            initializer = current_path / "__init__.py"
            if initializer.is_file():
                spec = importlib.util.spec_from_file_location(
                    package_name,
                    initializer,
                    submodule_search_locations=[str(current_path)],
                )
                if spec is None or spec.loader is None:
                    raise CapabilitySourceError(
                        f"Cannot create package import specification for {initializer}"
                    )
                package = importlib.util.module_from_spec(spec)
                sys.modules[package_name] = package
                newly_loaded.append(package_name)
                try:
                    spec.loader.exec_module(package)
                except Exception as exc:
                    sys.modules.pop(package_name, None)
                    newly_loaded.remove(package_name)
                    raise CapabilitySourceError(
                        f"Failed to import capability package {initializer}: {exc}"
                    ) from exc
            else:
                package = ModuleType(package_name)
                package.__package__ = package_name
                package.__path__ = [str(current_path)]
                package.__file__ = None
                package.__spec__ = importlib.machinery.ModuleSpec(
                    package_name, loader=None, is_package=True
                )
                package.__spec__.submodule_search_locations = [str(current_path)]
                sys.modules[package_name] = package
                newly_loaded.append(package_name)

        return package_name

    def _import_module(
        self, source_path: Path, newly_loaded: list[str]
    ) -> ModuleType:
        package_name = self._ensure_package(source_path.parent, newly_loaded)
        relative_module = source_path.relative_to(source_path.parent)
        module_name = f"{package_name}.{relative_module.stem}"

        cached = sys.modules.get(module_name)
        if cached is not None:
            return cached

        spec = importlib.util.spec_from_file_location(module_name, source_path)
        if spec is None or spec.loader is None:
            raise CapabilitySourceError(
                f"Cannot create import specification for {source_path}"
            )

        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        newly_loaded.append(module_name)
        try:
            spec.loader.exec_module(module)
        except Exception as exc:
            sys.modules.pop(module_name, None)
            newly_loaded.remove(module_name)
            raise CapabilitySourceError(
                f"Failed to import capability module {source_path}: {exc}"
            ) from exc
        return module

    def load(self) -> tuple[CapabilityModule, ...]:
        if not self.repository_path.exists():
            raise CapabilitySourceError(
                f"Capability repository does not exist: {self.repository_path}"
            )
        if not self.repository_path.is_dir():
            raise CapabilitySourceError("Capability repository path must be a directory")

        candidates: dict[str, CapabilityModule] = {}
        seen_versions: set[tuple[str, int]] = set()
        newly_loaded: list[str] = []
        existing_package_modules = {
            name for name in sys.modules
            if name == self._package_name or name.startswith(f"{self._package_name}.")
        }

        try:
            for source_path in sorted(self.repository_path.rglob("*.py")):
                if "__pycache__" in source_path.parts:
                    continue

                if source_path.name == "__init__.py":
                    # A package initializer is the public interface of a module
                    # package. The repository root initializer is infrastructure,
                    # not a capability candidate. Nested helper files are imported
                    # by the package interface and are not separate modules.
                    if source_path.parent == self.repository_path:
                        continue
                    package_name = self._ensure_package(source_path.parent, newly_loaded)
                    imported_module = sys.modules[package_name]
                elif source_path.parent == self.repository_path:
                    # Retain support for standalone modules at repository root.
                    imported_module = self._import_module(source_path, newly_loaded)
                else:
                    continue
                for module_class in vars(imported_module).values():
                    if not isinstance(module_class, type):
                        continue
                    # Ignore classes imported from helper modules; only inspect
                    # classes actually defined by the file currently discovered.
                    if (
                        source_path.name != "__init__.py"
                        and module_class.__module__ != imported_module.__name__
                    ):
                        continue
                    if not self._is_module_contract(module_class):
                        continue
                    if inspect.isabstract(module_class):
                        raise CapabilitySourceError(
                            f"Module implementation {module_class.__qualname__} "
                            f"in {source_path} does not implement ModuleContract"
                        )
                    if "CAPABILITY" not in vars(module_class):
                        continue

                    declaration = vars(module_class)["CAPABILITY"]
                    module = CapabilityModule.from_declaration(
                        declaration, str(source_path)
                    )
                    identity_version = (
                        module.module_identification,
                        module.module_version,
                    )
                    if identity_version in seen_versions:
                        raise CapabilitySourceError(
                            "Duplicate module identity and version: "
                            f"{module.module_identification} v{module.module_version}"
                        )
                    seen_versions.add(identity_version)

                    current = candidates.get(module.module_identification)
                    if current is None or module.module_version > current.module_version:
                        candidates[module.module_identification] = module
        except Exception:
            for module_name in tuple(sys.modules):
                if (
                    (module_name == self._package_name
                     or module_name.startswith(f"{self._package_name}."))
                    and module_name not in existing_package_modules
                ):
                    sys.modules.pop(module_name, None)
            raise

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
