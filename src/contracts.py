from abc import ABC, abstractmethod


class OperationParameters: ...
class OperationResults: ...


class ModuleContract(ABC):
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

    @abstractmethod
    def verify_parameters(self, parameters: OperationParameters) -> bool: ...

    @abstractmethod
    def verify_results(self, results: OperationResults) -> bool: ...

    @abstractmethod
    def execute(self, parameters: OperationParameters) -> OperationResults: ...
