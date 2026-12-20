"""Compatibility import for the canonical module implementation contract.

The executable contract is defined only in src.module_contract. Operation
parameter and result payloads are DataValue-validated values, not competing
placeholder classes.
"""
from .module_contract import ModuleContract

__all__ = ["ModuleContract"]
