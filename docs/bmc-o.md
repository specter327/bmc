# BMC-O — prototipo

## Responsabilidad

BMC-O es la autoridad del catálogo de capacidades. Descubre e importa los módulos Python ubicados en `src/modules`, publica sus contratos y administra tareas. No ejecuta operaciones de los módulos.

## Descubrimiento de módulos

`src/module_registry.py` recorre el paquete `src.modules` mediante importación dinámica. Cada módulo debe proporcionar una implementación concreta de `ModuleContract`.

La identificación es estable y la versión es un entero positivo. Si hay varias versiones para una identificación, se conserva únicamente la versión numérica más alta. Dos implementaciones con la misma identificación y versión son un error de catálogo.

No se utiliza `modules.json`: el código del módulo y su contrato constituyen la definición de capacidad.

## Contrato

Cada módulo declara:

- `module_identification`
- `module_version`
- `module_name`
- `module_description`
- `parameters_schema` (DataValue)
- `results_schema` (DataValue)
- `execute(parameters)`

BMC-O valida los parámetros al crear una tarea y valida los resultados cuando BMC-S finaliza su ejecución.

## API

- `GET /api/v1/health`
- `GET /api/v1/modules`
- `GET /api/v1/modules/{module_identification}`
- `GET /api/v1/tasks`
- `GET /api/v1/tasks/{task_identification}`
- `POST /api/v1/tasks`
- `POST /api/v1/tasks/claim`
- `POST /api/v1/tasks/{task_identification}/finish`

La reclamación es atómica: una tarea pasa de `PENDING` a `EXECUTING` bajo el mismo bloqueo que protege el registro. Solo el servidor al que se asignó puede reportar su finalización.

## Límites del prototipo

BMC-O escucha en `127.0.0.1:12221`. El módulo HTTP GET disponible solo puede acceder al servicio de prueba local `127.0.0.1:8080`.
