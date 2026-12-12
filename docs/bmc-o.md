# Aplicacion BMC-O
## Procesos

### Creacion de tarea

Responde:
1. ¿Que modulo?
2. ¿Que parametros? - Respecto a lo que EL modulo solicita -
3. Envia solicitud de creacion

### Solicitud de creacion

Solicitud:
Source -> POST /create-task (JSON body) -> BMC-O -> TaskRegistry

Respuesta - 200:
Source <- TaskIdentification <- BMC-O <- TaskRegistry

### Consulta de tareas

Responde:
1. ¿Que tareas hay disponibles?

### Solicitud de tarea

Responde:
1. ¿Me asignas esta tarea? Yo la ejecuto

### Finalizacion de tarea

Responde:
1. ¿Actualizas el registro? La he finalizado con estos resultados

## Prototipo

Un script monolitico escrito en Python.
1. Despliegua un servidor ASGI con Uvicorn y FastAPI en: 127.0.0.1:12221 (por defecto)
2. Carga y monta los modulos disponibles
> Actualmente solo: GET (modules/get.py)
3. Ofrece los endpoints HTTP: 
	- GET /tasks -> List[Task]
	> Consulta TODA la lista de tareas existentes
	- GET /tasks/pending
	> Consulta SOLO la lista de tareas pendientes
	- GET /tasks/finished
	> Consulta SOLO la lista de tareas finalizadas
	- GET /task/<\task-identification>
	> Solicita la informacion especifica de la tarea respectiva

	- POST /create-task
	> Solicita la informacion de la tarea, y la integra al Registro de Tareas
	- POST /start-task
	> Solicita la asignacion de una tarea para su ejecucion. Esta operacion RESERVA la tarea (bloqueo atomico excluyente) para brindar idempotencia y proteger ante condiciones de carrera
	> Incluye: OperationParameters
	- POST /finish-task
	> Envia resultados de la ejecucion de una tarea asignada
	> Incluye: OperationResults

Registro de modulos:
```python
class ModuleRegistry:
	modules: dict[Str, Module] = {}

	def exists_module(self, module_identification) -> bool: ...
	def get_module(self, module_identification) -> Optional[Module]: ...
	def mount_module(self, module: Module) -> str | bool: ...
```

Registro de tarea:
```python
class TaskRegistry:
	tasks: dict[str, Task] = {}

	def create_task(self, module_identification, operation_parameters) -> str | bool: ...
	def exists_task(self, task_identification) -> bool: ...
	def get_task(self, task_identification) -> Optional[Task]: ...
```

Parametros de operacion:
```python
class OperationParameters: ...
```

Resultados de operacion:
```python
class OperationResults: ...
```

> Los modelos de parametros de operacion y resultados de operacion DEBEN ser descritos por la operacion. Estos deben ser presentables y serializables en estructura de datos dict, y JSON. Asi, cada operacion indica con detalle que parametros recibe, y que resultados entrega (contrato).
> Aqui surge una duda pendiente a resolver: ¿Que estructura de datos sirve para representar adecuadamente este tipo de necesidad de especificacion, y validacion? Quizas usemos mi libreria: DataValue (https://github.com/specter327/datavalue)

Operacion:
```python
class ModuleContract(ABC):
	@abstractmethod
	def verify_parameters(self, parameters: OperationParameters) -> bool: ...

	@abstractmethod
	def execute(self, parameters: OperationParameters) -> OperationResults: ...
```

Estado de tarea:
```python
class TaskStatus(str, Enum):
	PENDING = "PENDING"
	FINISHED = "FINISHED"
	EXECUTING = "EXECUTING"
```

Tarea (dataclass):
```python
@dataclass
class Task:
	task_identification: str # Identificacion aleatoria y unica generada dinamicamente en la creacion de la tarea
	module_identification: str # Indica: Que modulo se utilizara
	task_status: TaskStatus # Estatus generico de tarea. Al comienzo: PENDING
	operation_parameters: dict # Parametros de la tarea. Debe cumplir con el contrato establecido por el modulo respectivo
	operation_results: Optional[dict] = None # Resultados de la tarea. Debe cumplir con el contrato establecido por el modulo respectivo

	@classmethod
	def create(cls, module_identification, operation_parameters) -> Task: ...
	# Al crearse: Valida la existencia del modulo, y valida con el modulo los parametros proporcionados

	# Serializacion -> Almacenamiento y transporte
	def to_dict(self) -> dict: ...
	def to_json(self) -> str: ...

	@classmethod
	def from_dict(cls) -> Task: ...
	
	@classmethod
	def from_json(cls) -> Task: ...

	# Cambio de estado
	def set_executing(self) -> bool: ...
	def set_finished(self, results) -> bool: ...
```