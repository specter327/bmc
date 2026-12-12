# BMC

BMC es una plataforma de orquestación y ejecución modular para entornos de pruebas autorizadas.

## Arquitectura del prototipo

- **BMC-O:** descubre los módulos de `src/modules`, mantiene el catálogo autoritativo, valida las solicitudes y administra el estado de las tareas.
- **BMC-S:** descubre sus implementaciones locales, compara sus contratos con el catálogo de BMC-O y ejecuta únicamente módulos compatibles.
- **Módulos:** implementan `ModuleContract` y describen parámetros/resultados mediante DataValue.

El catálogo no se mantiene en un archivo JSON. Se construye mediante importación dinámica de los módulos Python del paquete `src.modules`.

## Requisitos

Python 3.10 o posterior.

Instala la dependencia:

```bash
python -m pip install -r requirements.txt
```

## Ejecución local

El prototipo utiliza exclusivamente el servicio de prueba local `127.0.0.1:8080`. BMC-O escucha en `127.0.0.1:12221`.

1. Inicia tu servicio de prueba en `127.0.0.1:8080`.
2. Terminal 1:

   ```bash
   python bmc_o.py
   ```

3. Terminal 2:

   ```bash
   python bmc_s.py --threads 1
   ```

4. Terminal 3:

   ```bash
   python create_task.py --amount 1 --verbose
   ```

Opciones del consumidor:

```bash
python bmc_s.py --threads 4 --poll 0.5
python bmc_s.py --threads 4 --once
```

## API del prototipo

- `GET /api/v1/health`
- `GET /api/v1/modules` — catálogo autoritativo con esquemas DataValue.
- `GET /api/v1/modules/{module_identification}` — contrato de un módulo.
- `GET /api/v1/tasks`
- `GET /api/v1/tasks/{task_identification}`
- `POST /api/v1/tasks` — crea una tarea.
- `POST /api/v1/tasks/claim` — asignación exclusiva de una tarea compatible.
- `POST /api/v1/tasks/{task_identification}/finish` — registra resultados o error de ejecución.

## Integrar un módulo

1. Crear un archivo Python dentro de `src/modules/`.
2. Implementar una subclase concreta de `ModuleContract`.
3. Definir identificación, versión, nombre y descripción.
4. Exponer `parameters_schema` y `results_schema` mediante DataValue.
5. Implementar `execute(parameters)`.
6. Respetar las restricciones de seguridad del entorno de pruebas.

BMC-O y BMC-S descubrirán el módulo en el siguiente inicio del proceso. Si existen varias implementaciones con la misma identificación, el registro selecciona la versión numérica más alta; dos implementaciones con la misma identificación y versión se consideran ambiguas y provocan un error de descubrimiento.

La compatibilidad exige igualdad exacta del contrato publicado por BMC-O y el contrato local de BMC-S, incluyendo identificación, versión, metadatos y esquemas.

## Restricciones del prototipo

El módulo HTTP GET está limitado al servicio local `127.0.0.1:8080`. BMC-O también escucha únicamente en loopback. Este prototipo no configura despliegue remoto.
