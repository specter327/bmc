# BMC-O

## Estado de implementación

BMC-O está en transición desde el prototipo monolítico `bmc_o.py` hacia una aplicación compuesta sobre T-Shell Core. El nuevo punto de entrada es `bmc-o.py`.

La primera entrega de esta transición establece:

- Composición de aplicación mediante `TShellCore.app.App`.
- Ciclo de vida de servicios administrado por `ServicesPlatform`.
- Servicios fundamentales `CoreService`, `ServicesService` y `ASGIServerService`.
- `CapabilitySourceService`, que carga el repositorio local `src/modules` mediante el CapabilitySource existente.
- `KnowledgeSourceService`, adaptador inicial del backend PostgreSQL ya existente.
- Un único ASGIServer que monta los routers de los servicios bajo `/api/v1`.

La composición incluye `TaskOrchestratorService`, que valida y persiste definiciones de tareas/campañas sin despachar ni ejecutar trabajos, y `ServerOrchestratorService`, que consulta perfiles de servidores persistidos. No implementa reclamación, asignación ni ejecución remota. La persistencia de resultados de ejecución y progreso sigue pendiente.

## Requisitos

- Windows, GNU/Linux y macOS. Termux no es plataforma objetivo de BMC-O; consulta [compatibility.md](compatibility.md). GNU/Linux incluye distribuciones distintas de Ubuntu; Linux Mint es uno de los entornos de validación inicial.
- Python 3.10 o posterior.
- PostgreSQL es necesario cuando se integre la persistencia de KnowledgeSource; no es necesario para iniciar esta base de aplicación.
- Dependencias Python de `requirements.txt`, incluida la biblioteca T-Shell Core fijada a un commit concreto.

Instalación en un entorno virtual:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Ciclo de vida

Preparar la instalación local:

```bash
python bmc-o.py --deploy
```

Iniciar BMC-O:

```bash
python bmc-o.py --operate
```

Retirar el marcador de despliegue:

```bash
python bmc-o.py --retract
```

La ruta de datos predeterminada es `~/.local/share/bmc-o`. Puede cambiarse mediante `BMC_O_HOME`. El despliegue crea un marcador de instalación. La retracción elimina únicamente ese marcador e intenta retirar el directorio si queda vacío; no elimina archivos del operador ni recursos externos.

## Configuración del ASGIServer

Variables:

- `BMC_O_HOST`: dirección de escucha; predeterminado `0.0.0.0`.
- `BMC_O_PORT`: puerto TCP; predeterminado `12221`.

Ejemplo:

```bash
BMC_O_HOST=127.0.0.1 BMC_O_PORT=12221 python bmc-o.py --operate
```

El servidor HTTP es único. Los servicios funcionales aportan routers; no inician servidores independientes.

## API disponible en esta entrega

- `GET /api/v1/health`: estado básico de la aplicación.
- `GET /api/v1/services`: inventario y estado de los servicios.
- `GET /api/v1/capabilities/modules`: catálogo autoritativo de módulos cargados.
- `GET /api/v1/capabilities/modules/{module_identification}`: descripción de un módulo.
- `GET /api/v1/knowledge-source`: estado del adaptador KnowledgeSource y alcance de persistencia implementado.
- `GET /api/v1/tasks` y `GET /api/v1/tasks/{task_id}`: consulta de registros de tareas.
- `POST /api/v1/tasks`: valida y persiste una definición de tarea.
- `GET /api/v1/campaigns` y `GET /api/v1/campaigns/{campaign_id}`: consulta de campañas.
- `POST /api/v1/campaigns`: crea y persiste una campaña, opcionalmente con tareas validadas contra el catálogo exacto de módulos.
- `GET /api/v1/servers` y `GET /api/v1/servers/{server_id}`: consulta perfiles de entidades con rol `SERVER` persistidos explícitamente.

Los endpoints de inventario son de consulta. Las operaciones de tareas y campañas solo administran metadatos persistentes; no asignan ni ejecutan trabajos. El ASGIServer escucha en todas las interfaces por defecto; restringe `BMC_O_HOST` a loopback cuando no necesites acceso desde otros dispositivos. No se incorpora autenticación en esta fase.

## KnowledgeSource

El adaptador reconoce la configuración por variables `BMC_KNOWLEDGE_DB_*` definida por `KnowledgeSourceConfig`. Esta entrega no inicializa automáticamente el esquema ni establece una conexión de base de datos durante el arranque.

KnowledgeSource persiste perfiles de Entity, eventos de auditoría, registros de tareas y campañas. Los resultados de ejecución y el progreso agregado aún no están implementados. El esquema debe inicializarse explícitamente con una cuenta que tenga privilegios DDL antes de utilizar las operaciones persistentes; BMC-O no ejecuta migraciones automáticamente durante el arranque.

## CapabilitySource

CapabilitySource es local a la instalación BMC-O durante el MVP. `CapabilitySourceService` carga el catálogo desde `src/modules` y expone sus descripciones mediante el ASGIServer común. La importación dinámica ejecuta código Python; solo deben instalarse módulos de confianza en ese repositorio.

## Pruebas

Ejecutar desde la raíz del repositorio:

```bash
python -m pytest -q
```

Las pruebas de BMC-O verifican composición, límites de API, persistencia mediante dobles de prueba y comportamiento no destructivo de deploy/retract. No sustituyen todavía las pruebas end-to-end de BMC-O/BMC-S.


## Compatibilidad multiplataforma

BMC-O tiene como objetivos de compatibilidad Windows, GNU/Linux y macOS. La implementación y sus dependencias deben poder instalarse y ejecutarse en los tres sistemas operativos. La matriz normativa y el estado de verificación se mantienen en [compatibility.md](compatibility.md); GitHub Actions ejecuta la suite en runners nativos de cada plataforma.
