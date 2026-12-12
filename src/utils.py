from contracts import ModuleContract
import typing

class ModuleRegistry:
	def __init__(self) -> None:
		self._modules: typing.Dict[str, ModuleContract] = {}

	def exists_module(self, module_identification) -> bool:
		return module_identification in self._modules

	def get_module(self, module_identification) -> typing.Optional[ModuleContract]:
		return self._modules.get(module_identification, None)

	def mount_module(self, module: ModuleContract) -> str | bool:
		if self.exists_module(module.module_identification): return False

		self._modules[module.module_identification] = module
		return module.module_identification

class TaskRegistry:
	def __init__(self) -> None:
		self._tasks: typing.Dict[str, Task]