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

## BMC-S

El cliente utiliza como endpoint fijo:

```
http://10.202.154.93:12221
```

Puede comprobar la conectividad consultando `GET /api/v1/health`. La configuración fija evita depender de broadcast, enumeración de interfaces o secretos compartidos para descubrimiento.

## Alcance de la prueba

En esta etapa, `bmc_s.py` funciona como cliente de diagnóstico: ejecuta únicamente `GET /api/v1/health`, valida que la respuesta identifique a BMC-O y muestra el estado del servicio. No consulta módulos, no reclama tareas, no recibe ni ejecuta tareas y no reporta resultados.

La prueba valida conectividad IP, TCP y HTTP entre Termux y el computador. No representa todavía el flujo funcional de asignación y ejecución de tareas.
