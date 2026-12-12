# Conexión de prueba entre BMC-S y BMC-O

## Topología

La primera prueba utiliza USB tethering entre el computador y el celular:

- BMC-O (computador): `10.202.154.93`
- BMC-S (celular): `10.202.154.100`
- API de BMC-O: `http://10.202.154.93:12221`

Estas direcciones corresponden al entorno de prueba actual. No son valores universales para otros despliegues.

## BMC-O

El servidor HTTP de prueba escucha en `0.0.0.0:12221`, es decir, en todas las interfaces IPv4 disponibles. Esto permite que BMC-S acceda a través de la interfaz USB tethering.

El firewall del computador debe permitir conexiones TCP entrantes al puerto `12221` desde la red de tethering. Como el servidor escucha en todas las interfaces, el despliegue debe restringir el acceso mediante firewall.

## BMC-S: monitor persistente

El cliente utiliza como endpoint fijo:

```
http://10.202.154.93:12221
```

Al ejecutarse, `bmc_s.py` permanece activo y consulta periódicamente `GET /api/v1/health`. Si BMC-O no está disponible, el cliente continúa intentando la conexión; cuando vuelve a responder correctamente, BMC-S informa la recuperación.

Parámetros disponibles:

- `--orchestrator`: dirección IPv4 o hostname de BMC-O.
- `--port`: puerto HTTP (por defecto `12221`).
- `--timeout`: timeout por petición en segundos (por defecto `5`).
- `--interval`: intervalo entre comprobaciones en segundos (por defecto `5`).

Ejemplo:

```sh
python bmc_s.py --interval 5 --timeout 5
```

El proceso se detiene con `Ctrl+C` y muestra el tiempo que permaneció activo.

## Alcance de la prueba

El ciclo persistente es exclusivamente de monitorización de conectividad: ejecuta únicamente `GET /api/v1/health`. No consulta módulos, no reclama tareas, no recibe ni ejecuta tareas y no reporta resultados.

La prueba valida conectividad IP, TCP y HTTP entre Termux y el computador. No representa todavía el flujo funcional de asignación y ejecución de tareas.
