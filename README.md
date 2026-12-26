# BMC

## Descripción

BMC es un proyecto de software modular con una arquitectura centralizada.

## Componentes

- **BMC-O (Orchestrator):** componente de orquestación.
- **BMC-S (Server):** componente cliente que atiende tareas compatibles.
- **CapabilitySource:** repositorio autoritativo de módulos, artefactos y contratos `ModuleContract`, con API HTTP, autenticación y roles. BMC-O administra; BMC-S consulta y descarga. Consulta [docs/capability-source.md](docs/capability-source.md).
- **KnowledgeSource:** fuente persistente PostgreSQL del conocimiento de BMC. Solo BMC-O necesita conectarse; BMC-S no conoce ni utiliza directamente KnowledgeSource. Consulta [docs/knowledge-source.md](docs/knowledge-source.md).

## Modelo de dominio

Los conceptos de Identity, Entity, Role, Module, Task y Campaign, así como sus relaciones, se especifican en [docs/terminology.md](docs/terminology.md). Los modelos Python de identidad y entidad están en `src/entity.py`; los modelos Task y Campaign están en `src/types.py`.

## Identidad

BMC contempla identidad lógica UUIDv7 e identidad criptográfica Ed25519, incluyendo el uso previsto de firmas para tokens de autorización. La especificación y los aspectos pendientes se documentan en [docs/identity.md](docs/identity.md). Esta capacidad no forma parte del criterio de aceptación del MVP.

## Producto Mínimo Viable

El escenario de aceptación, el alcance y las exclusiones del MVP están definidos en [docs/mvp.md](docs/mvp.md).

## Objetivo de compatibilidad

BMC establece Windows, GNU/Linux y macOS como plataformas objetivo para BMC-O, KnowledgeSource y CapabilitySource; BMC-S también tiene como objetivo Termux. BMC-S en Termux se valida manualmente porque no hay un runner oficial hospedado para Android en este proyecto. Esta matriz no implica que todas las plataformas ya estén verificadas. Consulta [docs/compatibility.md](docs/compatibility.md) para el alcance normativo y los resultados de CI.

## Arquitectura de aplicación e interfaces

La composición prevista de BMC-O y BMC-S, sus interfaces, parámetros de ejecución y ciclos de vida se documentan en [docs/application-architecture.md](docs/application-architecture.md).

## WebGUI administrativa de BMC-O

Con BMC-O en ejecución, inicia el servidor WebGUI en otra terminal:

```sh
python webgui.py
```

Abre `http://127.0.0.1:12222` en el navegador del mismo computador. La interfaz consulta la API administrativa local de BMC-O y actualiza el panel cada tres segundos. BMC-O genera un token efímero al arrancar; el backend WebGUI lo utiliza localmente y no lo entrega al navegador. La WebGUI escucha únicamente en loopback.

El registro básico de actividad se alimenta de las solicitudes de reclamación. Para compartir explícitamente IP observada y sistema operativo, inicia BMC-S con la opción `--register`; BMC-O obtiene la IP de la conexión y BMC-S declara el sistema operativo. El país se determina opcionalmente mediante IPinfo Lite si el operador configura `BMC_IPINFO_TOKEN`. Una sesión se muestra activa mientras exista actividad observada durante los últimos 45 segundos. Tanto las tareas como el registro de servidores permanecen en memoria y se pierden al reiniciar BMC-O.

Para habilitar la bandera de país, configura un token de IPinfo Lite en el entorno de BMC-O mediante `BMC_IPINFO_TOKEN`. BMC-O consulta `https://api.ipinfo.io/lite/{ip}` por HTTPS durante el registro explícito de cada BMC-S y utiliza `country_code` y `country` para representar la bandera y el país. Si el token no está configurado, el proveedor no responde o la respuesta no es válida, el registro y la orquestación continúan sin geolocalización. La IP consultada se transmite a IPinfo; consulta sus condiciones y política de privacidad antes de habilitar el servicio.

Si BMC-O recibe conexiones mediante un proxy local (por ejemplo, un túnel ngrok), configura `BMC_TRUSTED_PROXIES` con la red exacta del proxy para que BMC-O pueda interpretar `X-Forwarded-For`. Para un proxy local en loopback: `BMC_TRUSTED_PROXIES=127.0.0.1/32,::1/128`. No confíes en cabeceras reenviadas de proxies que no controles.

## Conexión de prueba entre dispositivos

La primera prueba utiliza una dirección fija para BMC-O sobre USB tethering. BMC-O escucha en `0.0.0.0:12221` y BMC-S apunta a `http://10.202.154.93:12221`. BMC-S reclama y ejecuta tareas compatibles mediante los módulos instalados localmente. BMC-O valida, registra y asigna tareas, pero no ejecuta módulos. Consulta [docs/discovery.md](docs/discovery.md) para el flujo de prueba GetModule.

## Configuración de KnowledgeSource

Instalar dependencias:

```sh
python -m pip install -r requirements.txt
```

Configurar las variables `BMC_KNOWLEDGE_DB_HOST`, `BMC_KNOWLEDGE_DB_PORT`, `BMC_KNOWLEDGE_DB_USER`, `BMC_KNOWLEDGE_DB_NAME` y `BMC_KNOWLEDGE_DB_PASSWORD`. La conexión requiere TLS con validación de certificado. La contraseña debe inyectarse desde un gestor de secretos; no debe guardarse en el repositorio.

KnowledgeSource persiste perfiles, eventos de auditoría y definiciones de tareas/campañas que BMC-O le entrega explícitamente. No recolecta ni transmite datos automáticamente. La ejecución, los resultados y el progreso agregado aún no forman parte de esta integración. Detalles: [docs/knowledge-source.md](docs/knowledge-source.md).

## Privacidad de red (planteamiento hipotético)

La posible evaluación de Tor como tecnología de privacidad de transporte se documenta en [docs/tor-network.md](docs/tor-network.md). Es una propuesta hipotética, no forma parte del MVP ni representa una decisión de implementación.

## Ecosistemas independientes

Pueden existir múltiples ecosistemas BMC independientes. Cada operador administra su propio BMC-O, CapabilitySource y conjunto de instancias BMC-S, y distribuye a sus servidores el software, módulos, datos, archivos y paquetes de configuración necesarios. Un ecosistema no tiene relación ni confianza implícita con los demás. Consulta [docs/application-architecture.md](docs/application-architecture.md).
