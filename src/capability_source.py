"""Static, code-based discovery and validation of BMC capabilities.

Capability declarations are Python literals parsed with ast. DataValue schemas
are reconstructed only from their safe serialized representation; discovered
module source is never imported or executed.
"""
from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping

from datavalue import ComplexData, PrimitiveData
from datavalue.exceptions import DataValueException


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
    """Restore a DataValue schema through its restricted type deserializers."""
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
    except (TypeError, ValueError, DataValueException) as exc:
        raise CapabilitySourceError(f"Invalid DataValue schema for {label}: {exc}") from exc

    if schema.data_class is not True:
        raise CapabilitySourceError(
            f"DataValue schema for {label} must declare data_class=True"
        )
    return schema


def _validate_schema(schema, value: Any) -> bool:
    """Validate a value and require exact keys for root dictionary contracts."""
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
                f"CAPABILITY in {source_path} must be a literal dictionary"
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
    """Build the authoritative catalog from literal Python class declarations.

    A discoverable class inherits from ModuleContract and declares a literal
    class attribute named CAPABILITY. The attribute is parsed using
    ast.literal_eval; no module import, class construction, or operation
    execution takes place.
    """

    def __init__(self, repository_path: str | Path):
        self.repository_path = Path(repository_path)
        self._modules: dict[str, CapabilityModule] = {}

    @property
    def modules(self) -> tuple[CapabilityModule, ...]:
        return tuple(
            sorted(
                self._modules.values(),
                key=lambda item: item.module_identification,
            )
        )

    @staticmethod
    def _is_module_contract(class_node: ast.ClassDef) -> bool:
        return any(
            isinstance(base, ast.Name) and base.id == "ModuleContract"
            or isinstance(base, ast.Attribute) and base.attr == "ModuleContract"
            for base in class_node.bases
        )

    @staticmethod
    def _capability_declaration(class_node: ast.ClassDef, path: Path) -> Any | None:
        missing = object()
        for statement in class_node.body:
            value = missing
            if isinstance(statement, ast.Assign):
                if any(
                    isinstance(target, ast.Name) and target.id == "CAPABILITY"
                    for target in statement.targets
                ):
                    value = statement.value
            elif isinstance(statement, ast.AnnAssign):
                if (
                    isinstance(statement.target, ast.Name)
                    and statement.target.id == "CAPABILITY"
                ):
                    value = statement.value

            if value is not missing:
                if value is None:
                    raise CapabilitySourceError(
                        f"CAPABILITY for class {class_node.name} in {path} "
                        "must be a literal dictionary"
                    )
                try:
                    return ast.literal_eval(value)
                except (ValueError, TypeError, SyntaxError) as exc:
                    raise CapabilitySourceError(
                        f"CAPABILITY for class {class_node.name} in {path} "
                        "must contain only Python literals"
                    ) from exc
        return None

    def load(self) -> tuple[CapabilityModule, ...]:
        if not self.repository_path.exists():
            raise CapabilitySourceError(
                f"Capability repository does not exist: {self.repository_path}"
            )
        if not self.repository_path.is_dir():
            raise CapabilitySourceError(
                "Capability repository path must be a directory"
            )

        candidates: dict[str, CapabilityModule] = {}
        seen_versions: set[tuple[str, int]] = set()

        for source_path in sorted(self.repository_path.rglob("*.py")):
            if "__pycache__" in source_path.parts:
                continue
            try:
                source = source_path.read_text(encoding="utf-8")
                syntax_tree = ast.parse(source, filename=str(source_path))
            except (OSError, UnicodeError, SyntaxError) as exc:
                raise CapabilitySourceError(
                    f"Cannot inspect Python source {source_path}: {exc}"
                ) from exc

            for node in ast.walk(syntax_tree):
                if not isinstance(node, ast.ClassDef):
                    continue
                if not self._is_module_contract(node):
                    continue

                declaration = self._capability_declaration(node, source_path)
                if declaration is None:
                    continue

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
                        f"{module.module_identification} "
                        f"v{module.module_version}"
                    )
                seen_versions.add(identity_version)

                current = candidates.get(module.module_identification)
                if (
                    current is None
                    or module.module_version > current.module_version
                ):
                    candidates[module.module_identification] = module

        self._modules = candidates
        return self.modules

    def get(self, module_identification: str) -> CapabilityModule | None:
        return self._modules.get(module_identification)

    def is_compatible(
        self, module_identification: str, module_version: int
    ) -> bool:
        authoritative = self.get(module_identification)
        return (
            authoritative is not None
            and isinstance(module_version, int)
            and not isinstance(module_version, bool)
            and authoritative.module_version == module_version
        )

    def describe(self) -> list[dict[str, Any]]:
        return [module.to_dict() for module in self.modules]
