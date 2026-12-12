from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from datavalue import ComplexData


class OperationParameters(dict):
    """Validated module input payload."""


class OperationResults(dict):
    """Validated module output payload."""


class ModuleContract(ABC):
    """Runtime contract implemented by every discoverable BMC module."""

    @property
    @abstractmethod
    def module_identification(self) -> str: ...

    @property
    @abstractmethod
    def module_version(self) -> int: ...

    @property
    @abstractmethod
    def module_name(self) -> str: ...

    @property
    @abstractmethod
    def module_description(self) -> str: ...

    @property
    @abstractmethod
    def parameters_schema(self) -> ComplexData: ...

    @property
    @abstractmethod
    def results_schema(self) -> ComplexData: ...

    def _verify(self, value: Any, schema: ComplexData) -> bool:
        if not isinstance(value, dict):
            return False
        expected = set(schema.possible_values)
        if set(value) != expected:
            return False
        try:
            return schema.validate(value)
        except (TypeError, ValueError):
            return False

    def verify_parameters(self, parameters: OperationParameters | dict) -> bool:
        return self._verify(parameters, self.parameters_schema)

    def verify_results(self, results: OperationResults | dict) -> bool:
        return self._verify(results, self.results_schema)

    @abstractmethod
    def execute(self, parameters: OperationParameters) -> OperationResults: ...

    def describe(self) -> dict:
        return {
            "module_identification": self.module_identification,
            "module_version": self.module_version,
            "module_name": self.module_name,
            "module_description": self.module_description,
            "parameters": self.parameters_schema.to_dict(),
            "results": self.results_schema.to_dict(),
        }
