# Flujo de tareas de prueba entre BMC-S y BMC-O

## Topología

La prueba utiliza USB tethering:

- Computador: BMC-O en `10.202.154.93`.
- Celular (Termux): BMC-S.
- API de orquestación: `http://10.202.154.93:12221`.
- Servicio HTTP de destino: `http://10.202.154.93:8080/api/v1/instance/status`.

Estas direcciones son específicas del entorno de prueba.

## Responsabilidades

- **BMC-O** carga el catálogo mediante `CapabilitySource`, valida contratos, registra tareas, ofrece tareas pendientes y realiza su reclamación atómica. No importa ni ejecuta operaciones de módulos.
- **BMC-S** carga localmente los módulos instalados, consulta y reclama tareas compatibles, valida parámetros y resultados, ejecuta el módulo y reporta el resultado o el fallo.
- **GetModule** se ejecuta en BMC-S. Para esta prueba solo admite HTTP GET hacia la dirección, puerto y recurso fijos descritos arriba.

## API utilizada

- `GET /api/v1/health`: estado de BMC-O.
- `GET /api/v1/modules`: capacidades del catálogo autoritativo.
- `POST /api/v1/tasks`: registra una tarea después de validar identificación, versión y parámetros DataValue.
- `GET /api/v1/tasks`: consulta el estado de las tareas.
- `POST /api/v1/tasks/claim`: reclama atómicamente una tarea pendiente para el módulo y versión indicados.
- `POST /api/v1/tasks/{task_id}/finish`: BMC-S reporta resultados validados.
- `POST /api/v1/tasks/{task_id}/fail`: BMC-S reporta un fallo de ejecución.

Una consulta no reserva una tarea. La reclamación cambia su estado de `PENDING` a `EXECUTING` dentro del bloqueo de BMC-O; así, dos procesos no pueden reclamar simultáneamente la misma tarea.

## Preparación

En el computador, instalar dependencias:

```sh
python -m pip install -r requirements.txt
```

Iniciar BMC-O desde la raíz del repositorio:

```sh
python bmc_o.py
```

El servicio escucha en `0.0.0.0:12221`. Configurar el firewall para permitir el acceso TCP desde el enlace USB tethering al puerto 12221. Como escucha en todas las interfaces IPv4, no se debe exponer sin restricciones a otras redes.

El servidor destino debe estar escuchando en el computador en el puerto 8080 y servir el recurso `/api/v1/instance/status`.

En Termux, instalar las dependencias del repositorio e iniciar el trabajador desde la raíz del repositorio:

```sh
python -m pip install -r requirements.txt
python bmc_s.py
```

BMC-S permanece activo, reclama y ejecuta las tareas compatibles. Se detiene con `Ctrl+C`. Opciones disponibles: `--orchestrator`, `--port`, `--interval`, `--timeout` y `--server-id`.

Crear una tarea desde el computador, en otra terminal:

```sh
python create_task.py --amount 1 --verbose
```

El generador registra una tarea GetModule con estos parámetros:

- protocol: `HTTP`
- address: `10.202.154.93`
- port: `8080`
- resource: `/api/v1/instance/status`

## Límites de GetModule

La implementación de prueba no acepta destinos, puertos ni recursos arbitrarios. No sigue redirecciones HTTP, aplica un timeout de 5 segundos y limita el cuerpo recibido a 64 KiB. Solo realiza una solicitud GET al endpoint de prueba fijo.

## Estados de tarea

`PENDING` → `EXECUTING` → `FINISHED` o `FAILED`.

BMC-O conserva el estado y el resultado en memoria durante la ejecución del proceso; esta prueba todavía no persiste la cola de tareas en KnowledgeSource.
