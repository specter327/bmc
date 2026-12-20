"""Canonical executable contract for BMC capability module implementations."""
from abc import ABC, abstractmethod
from typing import Any


class ModuleContract(ABC):
    """Interface implemented by every executable BMC module.

    Module metadata and DataValue schemas are declared in the concrete class's
    CAPABILITY attribute. The package's __init__.py exposes that class as its
    public module interface.
    """

    @abstractmethod
    def execute(self, parameters: Any) -> Any:
        """Execute the module operation and return its result payload."""

    @abstractmethod
    def verify_parameters(self, parameters: Any) -> bool:
        """Validate parameters against the module's declared contract."""

    @abstractmethod
    def verify_results(self, results: Any) -> bool:
        """Validate results against the module's declared contract."""
