# Arquitectura de aplicación e interfaces BMC

## 1. Nomenclatura

- **BMC-O:** BMC Orchestrator.
- **BMC-S:** BMC Server.

BMC-O y BMC-S son aplicaciones diferenciadas que comparten criterios de composición, ciclo de vida e integración de interfaces. Sus objetivos operativos y sus interfaces de usuario no son idénticos.

Este documento establece la dirección arquitectónica y los contratos de composición previstos. No implica que todos los componentes descritos estén implementados o disponibles en la versión actual.

## 2. Modelo general de aplicación

BMC adoptará en gran medida la arquitectura y composición de Atlas, desarrollado en T-Shell. La referencia se utiliza por su enfoque de aplicaciones operadas como servicios, con interacción local y remota a través de interfaces híbridas y modos de operación automáticos o manuales.

La composición conceptual de cada aplicación se organiza en cuatro áreas, siguiendo la estructura de Atlas:

1. **Núcleo (Core):** fundamento de ejecución y composición.
2. **Interfaces (Interfaces):** adaptadores externos y autónomos de interacción.
3. **Servicios (Services):** capacidades funcionales e infraestructura de la aplicación.
4. **Aplicación (Application):** composición concreta que integra el núcleo y los servicios, y expone la API de aplicación.

Estas áreas son límites arquitectónicos y de responsabilidad; no implican que todas deban ejecutarse en un único proceso. En particular, las interfaces son procesos o consumidores externos: no forman parte de la composición operativa del núcleo ni se inician como servicios internos de la aplicación.

### 2.1 Núcleo de aplicación

El núcleo proporciona la infraestructura composicional y el entorno de ejecución común. Integra los mecanismos fundamentales de la aplicación, resuelve dependencias y mantiene el contexto de ejecución.

Su responsabilidad incluye la plataforma de servicios y los mecanismos de ciclo de vida del proceso. No absorbe la lógica funcional de los servicios ni implementa interfaces de usuario. La composición concreta de BMC-O se construye sobre este núcleo.

### 2.2 Plataforma de interfaces

Las interfaces son componentes externos y autónomos respecto de la instancia operativa de BMC-O. Se seleccionan y ejecutan de forma independiente mediante parámetros del ejecutable, siguiendo el modelo standalone de Atlas.

Cada interfaz es un consumidor de la API de aplicación correspondiente. CLI, Web y cualquier interfaz futura no se incorporan a la composición interna de servicios ni acceden directamente a ellos. Adaptan el contrato de la API a su modalidad de interacción, sin duplicar reglas de negocio ni establecer rutas de acceso paralelas.

La ejecución de una interfaz no debe iniciar una segunda instancia operativa de BMC-O. Debe conectarse a la API de una instalación que ya esté en modo --operate. La interfaz puede tener su propio proceso y ciclo de vida, independiente del proceso que mantiene la aplicación y su API.

### 2.3 Plataforma de servicios

La plataforma de servicios integra los servicios funcionales y de infraestructura que pertenecen a la aplicación. Administra su composición, dependencias, inicialización, arranque y detención mediante el contrato de ciclo de vida de proceso del núcleo.

Los servicios mantienen separadas sus responsabilidades funcionales de las representaciones de interfaz. Los mecanismos HTTP de la API se alojan en la capa de aplicación y no convierten al ASGIServer en propietario de la lógica funcional.

### 2.4 API de aplicación y consumidores

Cada aplicación, BMC-O y BMC-S, dispondrá de su propia **API de aplicación (Application API)**. Cada API define la superficie programática oficial para interactuar con las capacidades de su aplicación.

La API de aplicación actúa como fachada de acceso a los servicios. Recibe solicitudes, valida los contratos y delega la operación en los servicios correspondientes. No duplica la lógica funcional ni sustituye a la plataforma de servicios.

La API de aplicación es la superficie programática oficial para consumidores locales o remotos autorizados. Entre sus consumidores se encuentran:

- Las interfaces externas seleccionables, como CLI y Web.
- Aplicaciones, herramientas y clientes externos autorizados.
- Componentes internos que, por diseño, deban consumir la API en lugar de invocar directamente otros servicios.

Las interfaces externas se comunican con la API mediante sus clientes/adaptadores. No se habilitan rutas alternativas hacia los servicios funcionales.

### 2.5 ASGIServer

Cada aplicación dispondrá de un **ASGIServer** propio, responsable de alojar y servir su API de aplicación mediante ASGI.

El ASGIServer constituye la capa de servidor y transporte HTTP/ASGI; no es propietario de la lógica funcional ni reemplaza la API de aplicación. Su responsabilidad es recibir y procesar las conexiones, entregar las solicitudes a la API correspondiente y devolver las respuestas.

BMC-O y BMC-S mantienen servidores ASGI independientes, asociados a sus respectivas instancias y configuraciones. El ciclo de vida del ASGIServer debe quedar integrado en el ciclo de vida de la aplicación.

La disponibilidad de una API no implica que deba exponerse públicamente. La dirección de escucha, los controles de acceso y la exposición de red se configuran según el despliegue y las necesidades de cada aplicación.

## 3. BMC-O — BMC Orchestrator

### 3.1 Orientación operativa

BMC-O está orientado a operar como aplicación de infraestructura en servidores. Su interfaz principal será Web, ejecutada externamente y consumiendo la API de BMC-O.

La interfaz Web podrá exponerse a través de Internet cuando el despliegue lo requiera. En ese caso, el acceso deberá estar protegido por los mecanismos de autenticación, autorización y controles de acceso que correspondan al entorno. La exposición pública no se considera un requisito por defecto ni sustituye el endurecimiento del servidor.

### 3.2 Interfaces

| Interfaz | Responsabilidad |
|---|---|
| CLI | Interfaz externa de terminal; consume la API de BMC-O. |
| Web | Interfaz gráfica externa principal; consume la API de BMC-O. |
| ExecutionParametersInterface | Interpreta los parámetros del ejecutable y selecciona el modo o interfaz solicitado. |

La CLI no replica las funciones administrativas de Web. Las operaciones de administración se realizan mediante la API, principalmente a través de la interfaz Web.

### 3.3 Composición de servicios de BMC-O

La composición de BMC-O reutilizará como base la arquitectura y los patrones de implementación de Atlas, perteneciente al ecosistema T-Shell. La reutilización se realizará por componentes y contratos: los servicios genéricos podrán incorporarse directamente cuando sus dependencias y configuración sean compatibles; los que dependan de contratos propios de Atlas deberán adaptarse. La similitud arquitectónica no implica compatibilidad automática ni que copiar archivos sea suficiente.

#### Servicios fundamentales reutilizables

La base de BMC-O podrá reutilizar o adaptar los servicios de infraestructura y composición que Atlas ya organiza:

| Servicio | Responsabilidad general |
|---|---|
| `App` | Composición y construcción de la aplicación. |
| `ASGIServer` | Servidor HTTP/ASGI que aloja la API de aplicación y sus routers. |
| `Core` | Núcleo y contexto de ejecución de la aplicación. |
| `Deployment` | Preparación e instalación de recursos del despliegue. |
| `Instance` | Gestión del estado y los recursos asociados a una instancia. |
| `Interfaces` | Integración y selección de interfaces externas standalone. |
| `Lifecycle` | Coordinación de `deploy`, `operate` y `retract`. |
| `Logging` | Configuración e infraestructura de registro. |
| `Persistence` | Mecanismos generales de persistencia de ejecución y datos. |
| `Services` | Composición, dependencias y ciclo de vida de servicios. |
| `Storage` | Preparación y administración del almacenamiento. |

Esta lista identifica áreas reutilizables de Atlas/T-Shell, no una declaración de que todos esos servicios ya estén integrados en BMC. Antes de incorporarlos se deben conservar sus contratos, dependencias, orden de inicialización y responsabilidades originales, adaptando únicamente los puntos de integración que BMC requiera.

#### Servicios funcionales propios de BMC-O

La lógica específica de orquestación se distribuirá entre servicios funcionales diferenciados:

| Servicio | Responsabilidad |
|---|---|
| `KnowledgeSourceService` | Acceso al conocimiento persistente de BMC: entidades, tareas, campañas, estados, progreso, resultados y auditoría. |
| `CapabilitySourceService` | Administración del repositorio local de módulos y del catálogo de capacidades y contratos. |
| `TaskOrchestratorService` | Gestión del ciclo de vida y coordinación de tareas y campañas. |
| `ServerOrchestratorService` | Gestión de los servidores BMC-S, sus sesiones y su relación operativa con BMC-O. |

Estos servicios pertenecen a la composición de BMC-O y mantienen límites funcionales separados. No deben confundirse con los servicios genéricos de infraestructura reutilizados de Atlas.

#### API y montaje en ASGIServer

Cada servicio funcional que exponga operaciones HTTP proporciona su propio router/API conforme al contrato de la aplicación. El ASGIServer de BMC-O es el servidor común: durante la composición y preparación de la aplicación, los routers de los servicios se incorporan a la API raíz y se sirven desde ese único ASGIServer.

Por tanto:

- `KnowledgeSourceService` y `CapabilitySourceService` son servicios de la aplicación, no servidores HTTP independientes.
- Cada uno conserva su límite funcional y su router/API.
- El montaje de routers se realiza explícitamente durante la preparación de la aplicación; registrar un servicio en la plataforma no implica por sí solo que sus rutas queden expuestas.
- El ASGIServer gestiona transporte HTTP/ASGI y ciclo de vida del servidor, pero no absorbe la lógica de KnowledgeSource ni CapabilitySource.
- Los consumidores acceden mediante la API de aplicación; las interfaces no invocan directamente los servicios funcionales.

#### Ubicación de las fuentes en el MVP

Durante el MVP, `CapabilitySource` será un repositorio administrado localmente por BMC-O y formará parte de su composición como `CapabilitySourceService`. No se desplegará como un proceso, servidor o dispositivo independiente. Su API/router se montará en el ASGIServer de BMC-O.

`KnowledgeSourceService` también formará parte de la composición de BMC-O y expondrá su API mediante el mismo ASGIServer. La persistencia de KnowledgeSource se apoya en PostgreSQL, que constituye el almacenamiento de datos y no otro orquestador ni un servidor BMC adicional.

Esta composición lógica no significa que todo el almacenamiento resida en memoria o dentro del proceso: el repositorio de módulos de CapabilitySource es local a la instalación de BMC-O, mientras que KnowledgeSource conserva su backend PostgreSQL según su configuración.

La posibilidad de separar o compartir estos servicios entre varias instancias BMC-O pertenece a una evolución futura y no modifica la topología ni los requisitos del MVP.

## 4. BMC-S — BMC Server

### 4.1 Orientación operativa

BMC-S es una aplicación estacionaria e instalable, no un proceso efímero. Su experiencia de uso sigue el contrato de ciclo de vida de Atlas y la misma composición arquitectónica de cuatro áreas que BMC-O: Core, Interfaces, Services y Application.

El ciclo de vida del software se controla mediante `--deploy`, `--operate` y `--retract`. La instancia operativa mantiene sus servicios y prepara/exhibe su API de aplicación. Las interfaces son consumidores externos y standalone; no forman parte del proceso principal ni deben iniciar una segunda instancia BMC-S.

BMC-S requiere además una configuración de vinculación con el BMC-O al que atiende. Esta configuración es independiente del ciclo de vida del software: instalar BMC-S no determina por sí mismo qué orquestador atenderá.

### 4.2 Interfaces

| Interfaz | Responsabilidad |
|---|---|
| CLI | Interacción mediante terminal y operaciones de administración disponibles a través de la API de BMC-S. |
| Web | Interfaz gráfica externa que consume la API de BMC-S. |
| ExecutionParametersInterface | Interpreta los parámetros del ejecutable y selecciona el modo o interfaz solicitado. |

Las interfaces se seleccionan y ejecutan de forma standalone. No acceden directamente a los servicios funcionales ni se inician como parte de `--operate`.

## 5. Parámetros de ejecución

BMC-O expone un contrato reducido de parámetros de ejecución que separa el ciclo de vida del software de la selección de interfaces externas. La estructura de parámetros podrá compartirse con BMC-S cuando corresponda, sin imponerle interfaces que no estén implementadas en esa aplicación.

| Parámetro | Propósito |
|---|---|
| `--help` | Mostrar ayuda y uso del ejecutable. |
| `--deploy` | Desplegar los recursos de software de la aplicación. |
| `--operate` | Operar una instalación existente. |
| `--retract` | Replegar los recursos de software desplegados. |
| `--interface-<name>` | Ejecutar de forma standalone una interfaz externa registrada por nombre. |

### 5.1 ExecutionParametersInterface

`ExecutionParametersInterface` es el punto de entrada para interpretar los parámetros del ejecutable. Su responsabilidad consiste en identificar y validar la operación solicitada y entregar esa decisión al mecanismo de composición o ciclo de vida correspondiente.

No debe contener la implementación funcional de `deploy`, `operate` o `retract`, ni implementar las funciones propias de las interfaces seleccionables.

### 5.2 Reglas del contrato

- `--help` muestra la ayuda y finaliza sin iniciar una instancia operativa.
- `--deploy`, `--operate` y `--retract` son modos distintos y mutuamente excluyentes.
- `--interface-<name>` ejecuta una interfaz externa existente y registrada en modo standalone; no instala ni crea interfaces.
- Las interfaces seleccionables no se inician como parte de `--operate` ni se incorporan a la plataforma de servicios.
- Una interfaz desconocida o no disponible debe producir un error explícito.
- Una interfaz no debe iniciar ni detener la instancia operativa de BMC-O. Consume su API y mantiene su propio ciclo de vida.
- La selección de una interfaz no debe confundirse con el despliegue del software.
- `--help` muestra las operaciones y los nombres de interfaces realmente disponibles en la versión ejecutada.
- Los parámetros de ciclo de vida son mutuamente excluyentes entre sí. La selección de interfaz es un modo standalone y no se combina con `--deploy`, `--operate` ni `--retract`.

Ejemplos de invocación:

```sh
./bmc-o.py --help
./bmc-o.py --deploy
./bmc-o.py --operate
./bmc-o.py --retract
./bmc-o.py --interface-cli
./bmc-o.py --interface-web

./bmc-s.py --help
./bmc-s.py --deploy
./bmc-s.py --operate
./bmc-s.py --retract
./bmc-s.py --interface-cli
```

Los ejemplos muestran el contrato objetivo. Para BMC-O, `cli` y `web` son los nombres canónicos de interfaz. La disponibilidad efectiva depende de que la interfaz esté implementada y registrada. La interfaz se ejecuta como consumidor externo de una instancia operativa; no se despliega ni se instala mediante el parámetro de selección.

## 6. Separación de ciclos de vida

La composición de Atlas distingue dominios de ciclo de vida que BMC también deberá mantener separados.

### 6.1 Ciclo de vida del software de aplicación

Representa el estado de los recursos instalados o desplegados de la aplicación:

- **Deploy:** prepara e instala los recursos necesarios para disponer de la aplicación.
- **Operate:** valida y utiliza una instalación existente.
- **Retract:** retira los recursos que pertenecen al despliegue de la aplicación.

Estas operaciones no son equivalentes a iniciar o detener un proceso.

### 6.2 Ciclo de vida del proceso

Representa la existencia del proceso de aplicación y su ejecución en el sistema operativo. Incluye la composición en memoria, inicialización, arranque, operación y detención ordenada.

Un proceso puede iniciarse para ejecutar una operación de despliegue o repliegue y finalizar después. Del mismo modo, detener un proceso no debe interpretarse como un repliegue del software.

### 6.3 Ciclo de vida de la instancia

Representa el estado de una instancia concreta de la aplicación: su identidad, configuración, recursos asociados y condición operativa.

La instancia debe poder distinguirse de la definición del software y del proceso que la ejecuta.

### 6.5 Ciclo de vida operativo de BMC-O

La experiencia de administración de BMC-O seguirá el contrato de ciclo de vida de Atlas, de T-Shell. El operador interactúa con un único ejecutable y tres operaciones explícitas para instalar, operar y retirar la aplicación. Las interfaces se invocan por separado mediante parámetros standalone y no forman parte de estas operaciones:

La experiencia de administración de BMC-O seguirá el contrato de ciclo de vida de Atlas, de T-Shell. El operador interactúa con un único ejecutable y tres operaciones explícitas:

```sh
./bmc-o.py --deploy
./bmc-o.py --operate
./bmc-o.py --retract
```

Estas operaciones representan el ciclo de vida del software instalado, no simples alias para iniciar o detener el proceso.

#### Deploy — instalación del despliegue

`./bmc-o.py --deploy`

Prepara e instala los recursos necesarios para que BMC-O pueda operar. Esto incluye sus mecanismos de almacenamiento y los mecanismos de persistencia de ejecución que permitan mantener BMC-O como servicio administrado por el sistema operativo.

La operación debe:
- preparar la estructura y los recursos propios de la instalación;
- instalar o configurar los mecanismos de persistencia de ejecución;
- dejar la instalación en condiciones de ser operada;
- finalizar después de completar el despliegue, sin mantener la instancia operativa en primer plano.

Deploy no equivale a operar BMC-O ni a iniciar permanentemente su API.

#### Operate — operación de una instalación existente

`./bmc-o.py --operate`

Carga y valida una instalación previamente desplegada e inicia la instancia operativa de BMC-O. Durante esta operación se inicializan sus servicios y se inicia su ASGIServer; al quedar operativo, la API de aplicación de BMC-O estará disponible para sus consumidores autorizados.

Operate mantiene el proceso en ejecución mientras la instancia presta sus servicios. No debe crear una instalación nueva ni reinstalar los recursos de persistencia en cada inicio. La operación presupone que Deploy ya se realizó correctamente.

#### Retract — retirada del despliegue

`./bmc-o.py --retract`

Retira los recursos instalados por el ciclo de despliegue de BMC-O, incluidos los mecanismos de persistencia de ejecución, los recursos de despliegue y la estructura de almacenamiento que pertenezca a la instalación.

Retract no es equivalente a detener el proceso. Si BMC-O está operando, primero debe producirse una detención ordenada de la instancia; después se retira el despliegue. La operación debe limitarse a recursos propiedad de BMC-O y no eliminar datos externos ni recursos compartidos que no pertenezcan a su instalación.

#### Separación de responsabilidades y comportamiento

- El **Entrypoint** interpreta los parámetros y transfiere el control al **Launcher**.
- El **Launcher** compone la aplicación y delega la operación seleccionada en el mecanismo de ciclo de vida.
- El servicio de ciclo de vida coordina los participantes específicos de instalación, despliegue y persistencia.
- Los servicios ordinarios de BMC-O mantienen su ciclo de vida de proceso (`start`/`stop`); no necesitan implementar individualmente `deploy`, `operate` o `retract`.
- La instalación de persistencia de ejecución pertenece al ciclo de vida del software. El inicio y detención de los servicios en memoria pertenecen al ciclo de vida del proceso.
- `--deploy`, `--operate` y `--retract` son modos mutuamente excluyentes.
- Un despliegue fallido debe revertir únicamente los recursos creados por esa invocación y preservar los recursos preexistentes.
- `--retract` es una operación destructiva y no debe realizar una reversión automática que reconstruya el despliegue retirado.

La composición concreta de los participantes de almacenamiento, despliegue y persistencia, así como los detalles del mecanismo de servicio del sistema operativo, se definirán durante la implementación. El contrato externo de uso permanece el indicado por los tres comandos anteriores.

### 6.6 Ciclo de vida operativo de BMC-S

BMC-S utiliza el mismo contrato de ciclo de vida de Atlas y la misma experiencia externa de BMC-O, mediante su propio ejecutable:

```sh
./bmc-s.py --help
./bmc-s.py --deploy
./bmc-s.py --operate
./bmc-s.py --retract
```

Las interfaces se consumen por separado:

```sh
./bmc-s.py --interface-cli
./bmc-s.py --interface-web
```

#### Deploy — instalación del despliegue

`./bmc-s.py --deploy`

Prepara e instala BMC-S y los recursos que necesita para operar. Incluye los mecanismos de almacenamiento y persistencia de ejecución que correspondan a la instalación. La operación deja el software preparado para el siguiente modo y finaliza; no mantiene la instancia operativa ni inicia de forma persistente su API.

#### Operate — operación de una instalación existente

`./bmc-s.py --operate`

Carga y valida la instalación desplegada, inicializa la instancia y sus servicios, y establece BMC-S como instancia operativa. Prepara e inicia su API de aplicación mediante el ASGIServer correspondiente, dejándola disponible para los consumidores autorizados.

La operación requiere que exista una configuración válida que indique el BMC-O atendido. Si esa configuración no está disponible o no cumple el contrato, BMC-S debe informar un error explícito y no operar como si estuviera vinculado a un orquestador. `--operate` no instala ni repara silenciosamente el despliegue.

#### Retract — retirada del despliegue

`./bmc-s.py --retract`

Detiene ordenadamente la instancia si está operando y retira la instalación de BMC-S, incluidos los mecanismos de persistencia de ejecución y los recursos de despliegue que sean propiedad de esa instalación. No debe eliminar configuraciones o recursos externos/compartidos que no pertenezcan a BMC-S.

#### Separación de responsabilidades

- Entrypoint y Launcher interpretan el modo y coordinan la composición, siguiendo el contrato de Atlas.
- El ciclo de vida del software coordina almacenamiento, despliegue y persistencia.
- El Core y su plataforma de servicios administran el ciclo de vida del proceso (`start`/`stop`).
- Los servicios funcionales no tienen que implementar individualmente `deploy`, `operate` o `retract`.
- `--deploy`, `--operate` y `--retract` son mutuamente excluyentes.
- Un despliegue fallido revierte únicamente recursos creados por esa invocación y preserva los recursos preexistentes.
- `--retract` es destructivo y no realiza rollback automático para reconstruir lo retirado.
- `--help` muestra el contrato de ejecución y las interfaces realmente disponibles.
- `--interface-<name>` es un modo standalone, no se combina con los modos de ciclo de vida y no inicia la aplicación ni sus servicios.

La implementación concreta de los participantes de almacenamiento, despliegue y persistencia, así como el mecanismo del sistema operativo, queda sujeta a la implementación. El contrato externo se mantiene alineado con Atlas.

### 6.4 Instancia operativa e instancias no propietarias

La arquitectura debe distinguir entre:

- **Instancia operativa:** instancia que mantiene la operación de la aplicación y sus servicios.
- **Instancia no propietaria:** instancia o proceso auxiliar que consume una interfaz local o se conecta a la instancia operativa, sin asumir la propiedad de sus recursos ni iniciar una segunda operación independiente.

La separación evita confundir una interfaz cliente con otra instancia operativa. Los mecanismos concretos de identificación, exclusión y vinculación deberán definirse en los contratos de instancia.

## 7. Composición funcional de los servicios

Como criterio de composición, un servicio puede organizarse en componentes diferenciados:

```text
Service
├── Functional
├── API
└── WebGUI
```

- **Functional:** contiene la responsabilidad funcional del servicio.
- **API:** expone el contrato programático del servicio cuando corresponda.
- **WebGUI:** proporciona su representación gráfica cuando corresponda.

La API y la WebGUI deben consumir la funcionalidad del servicio, no duplicarla. La fragmentación permite desarrollar y mantener cada superficie de forma independiente, aunque un cambio en el contrato funcional puede requerir actualizar sus adaptadores de API o WebGUI.

No todos los servicios están obligados a ofrecer API y WebGUI propias. Una interfaz puede ser proporcionada por una plataforma compartida.

## 8. Plataformas y frameworks adoptados

BMC utilizará como referencias y componentes de su entorno de desarrollo:

- **SCIC-Framework:** marco de composición y soporte de aplicación.
- **SCIC-CLI:** soporte para la interfaz de línea de comandos.

Su integración deberá respetar los contratos de BMC y la separación entre núcleo, interfaces y servicios. La adopción de estos componentes no elimina la necesidad de definir las responsabilidades específicas de BMC.

## 9. Referencia arquitectónica

La referencia principal para esta composición es el desarrollo de T-Shell, particularmente Atlas y sus contratos de interfaz, servicios y ciclo de vida:

- [T-Shell Development](https://github.com/specter327/t-shell-development)
- [Atlas — Application Interface](https://github.com/specter327/t-shell-development/blob/main/tests/11/atlas/docs/atlas_application_interface.md)
- [Atlas — Lifecycle](https://github.com/specter327/t-shell-development/blob/main/tests/11/atlas/docs/lifecycle.md)
- [Atlas — Services](https://github.com/specter327/t-shell-development/blob/main/tests/11/atlas/docs/services.md)

BMC adopta esta arquitectura como base de composición y organización. Los contratos y servicios concretos de Atlas no se consideran automáticamente parte de BMC: cada integración deberá responder a las responsabilidades y necesidades de BMC-O o BMC-S.

## 10. Estructura del código de las aplicaciones

BMC-O y BMC-S adoptarán una organización de código semejante. La estructura física de cada aplicación separará el punto de entrada, el launcher, la composición de la aplicación, las interfaces y los servicios.

```text
bmc-X/
 bmc-x.py                 <- Entrypoint
 launcher.py              <- Launcher
 src/
   core/                  <- Núcleo composicional y runtime
   interfaces/            <- Interfaces externas standalone
     cli.py
     web.py
     api_client.py
   services/              <- Servicios de aplicación
     application/
       instance/
       storage/
       ...
     bmcx/
       ...
   app.py                 <- Composición concreta de la aplicación
```

La notación `bmc-X` y `bmc-x.py` representa la aplicación concreta: `bmc-o/` con `bmc-o.py` para BMC-O, y `bmc-s/` con `bmc-s.py` para BMC-S.

### 10.1 Organización arquitectónica: Core, Interfaces, Services y Application

La estructura interna sigue la composición de Atlas y separa explícitamente cuatro áreas:

- **Core (`src/core/`):** mecanismos composicionales y de runtime. Proporciona el entorno de ejecución, la plataforma de servicios y los mecanismos comunes de ciclo de vida de proceso.
- **Interfaces (`src/interfaces/`):** implementaciones externas y autónomas de interacción. Se ejecutan bajo demanda y consumen la API de aplicación mediante `api_client.py`.
- **Services (`src/services/`):** servicios funcionales y de infraestructura que pertenecen a la instancia concreta (BMC-O o BMC-S) y son administrados por la plataforma de servicios del núcleo.
- **Application (`src/app.py`):** composición específica de BMC-O o BMC-S. Integra Core y Services, configura la API de aplicación y el ASGIServer correspondiente.

Las interfaces son hermanas arquitectónicas de la aplicación, no dependencias que deban iniciarse dentro de ella. El ejecutable y el launcher permiten seleccionar una interfaz standalone, mientras que los modos de ciclo de vida componen la aplicación propiamente dicha.

### 10.2 Punto de entrada y composición

- **Entrypoint (`bmc-x.py`):** punto de entrada ejecutable. Mantiene una responsabilidad reducida y transfiere el control al launcher.
- **Launcher (`launcher.py`):** coordina el modo de ejecución solicitado y el inicio de la composición de la aplicación.
- **Application (`src/app.py`):** declara la composición concreta de BMC-O o BMC-S, integrando el núcleo y los servicios correspondientes, y exponiendo su API de aplicación. Las interfaces externas no forman parte de esta composición.

### 10.3 Interfaces

El directorio `src/interfaces/` contiene implementaciones de interfaces autónomas, no servicios que se inicien dentro de la instancia operativa. Para BMC-O y BMC-S contempla las interfaces que cada aplicación registre, como `cli.py` y `web.py`:

- `cli.py`: interfaz de terminal seleccionada mediante `--interface-cli`.
- `web.py`: interfaz gráfica seleccionada mediante `--interface-web`.
- `api_client.py`: cliente que invoca la API de aplicación. CLI y Web utilizan este adaptador y no acceden directamente a los servicios funcionales.

La interpretación de parámetros del ejecutable pertenece al límite de entrada/launcher (`ExecutionParametersInterface`), no a una interfaz de usuario. La selección de una interfaz externa debe instanciar y ejecutar únicamente esa interfaz, sin construir ni iniciar la aplicación BMC-O. La interfaz Web puede disponer de su propio servidor de presentación, pero ese servidor es externo a la instancia BMC-O y consume su API.

La presencia de un módulo en el esquema no implica que deba estar implementado o habilitado en ambas aplicaciones.

### 10.4 Servicios

El paquete `src/services/` separa los servicios por dominio:

- `application/`: servicios transversales de infraestructura y ciclo de vida de la aplicación, por ejemplo `instance/` y `storage/`.
- `bmcx/`: servicios específicos de BMC-O o BMC-S, según la aplicación.

Los subdirectorios son ilustrativos. Cada aplicación incorporará los servicios que correspondan a sus responsabilidades, conservando la separación entre servicios comunes de aplicación y servicios específicos del componente.

### 10.5 Paquetes de módulos

Los módulos funcionales se organizan como paquetes Python bajo `src/modules/`. Cada módulo tiene un directorio propio; su `__init__.py` constituye la interfaz pública y expone la implementación que cumple el contrato canónico `ModuleContract`; la clase de implementación declara sus metadatos `CAPABILITY`.

```text
src/
  modules/
    get/
      __init__.py  # Interfaz pública del módulo Get
      ...
    another_module/
      __init__.py
      ...
```

Los archivos auxiliares permanecen dentro del paquete correspondiente. CapabilitySource descubre las declaraciones mediante importación dinámica y construye sus registros descriptivos. El paquete es la unidad funcional ejecutable; `CapabilityModule` es el registro de metadatos derivado de su declaración, no una implementación alternativa.

La importación dinámica ejecuta código Python. Por ello, el repositorio local de módulos debe contener únicamente paquetes de confianza instalados y controlados por el operador.

## 11. Herencia arquitectónica

La arquitectura de BMC toma como referencia dos niveles de T-Shell, con responsabilidades diferenciadas.

### 11.1 Núcleo composicional: T-Shell Core

El núcleo composicional de BMC-O y BMC-S tendrá como base **T-Shell Core**:

- [T-Shell Core Library](https://github.com/specter327/t-shell-core-library)

Esta referencia corresponde al modelo de composición del núcleo de aplicación, integración de plataformas y servicios y administración del contexto de ejecución. BMC mantendrá sus propias composiciones y contratos específicos; esto no implica copiar todo el código de T-Shell Core ni adoptar automáticamente todas sus capacidades.

### 11.2 Estructura de aplicación: Atlas y Echo

La organización de la aplicación y la distribución de sus componentes tomarán como referencia **T-Shell Atlas y Echo**, dentro de:

- [T-Shell Development — tests/11](https://github.com/specter327/t-shell-development/tree/main/tests/11/)
- [Atlas](https://github.com/specter327/t-shell-development/tree/main/tests/11/atlas)
- [Echo](https://github.com/specter327/t-shell-development/tree/main/tests/11/echo)

Estas referencias orientan la separación entre entrypoint, launcher, aplicación, interfaces y servicios. Su adaptación a BMC responderá a las necesidades y contratos propios de BMC-O y BMC-S; no implica trasladar literalmente todas las implementaciones de Atlas o Echo.

## 12. Modelo de despliegue y evolución operativa

BMC seguirá una progresión de validación local a despliegue distribuido. El despliegue público no es un requisito para el MVP; se realizará después de integrar y probar las aplicaciones en dispositivos propios.

### 12.1 Desarrollo y validación local

Durante la etapa inicial:

- BMC-O se ejecutará en un computador propio con GNU/Linux (Linux Mint).
- BMC-S se ejecutará en un celular propio mediante Termux.
- Se podrá ejecutar otra instancia BMC-S desde un terminal independiente del computador.
- La conectividad de prueba podrá utilizar una red local o USB tethering.

Las plataformas de interés inmediato son GNU/Linux y Termux, por ser las disponibles para las primeras pruebas. La matriz general de compatibilidad se mantiene en [compatibility.md](compatibility.md); este foco inicial no reduce el objetivo de compatibilidad documentado.

### 12.2 Preparación del despliegue

Después de demostrar el flujo funcional local y el escalamiento con varias instancias BMC-S, se preparará el despliegue:

- Consolidar las aplicaciones y sus dependencias.
- Documentar instalación, configuración, operación y mantenimiento.
- Preparar BMC-O para operar en un dispositivo servidor con GNU/Linux.
- Preparar BMC-S para conectarse desde dispositivos independientes a través de Internet.
- Validar la configuración de red y los controles de acceso correspondientes al entorno de despliegue.

### 12.3 Despliegue distribuido posterior

En la etapa de operación real, el modelo previsto será:

| Componente | Ubicación prevista |
|---|---|
| BMC-O | VPS con GNU/Linux, accesible a través de Internet |
| BMC-S | Dispositivos independientes de colaboradores voluntarios |
| Plataformas iniciales de BMC-S | GNU/Linux y Termux |
| Comunicación | A través de Internet entre BMC-O y las instancias BMC-S |

BMC-O tendrá el rol de orquestador central y BMC-S atenderá las tareas desde los dispositivos en los que esté instalado. La participación de colaboradores requiere que estos instalen y ejecuten BMC-S voluntariamente y autoricen las tareas que acepten realizar.

La exposición de BMC-O en un VPS requiere configurar adecuadamente la superficie de red y proteger sus interfaces administrativas y API. Que el VPS sea accesible desde Internet no significa que todas sus interfaces deban quedar expuestas públicamente.

El despliegue en VPS, la incorporación de colaboradores y la ejecución de tareas reales pertenecen a una etapa posterior a la validación local. El criterio de aceptación del MVP y su secuencia están definidos en [mvp.md](mvp.md).

## 13. Estado de esta especificación

Este documento registra la dirección arquitectónica acordada y distingue el contrato objetivo del estado real del código. La composición completa basada en Core, Interfaces, Services y Application, así como el ciclo de vida `--deploy` / `--operate` / `--retract` y el contrato standalone de `--interface-*`, todavía requieren implementación. Existe una WebGUI administrativa inicial independiente, descrita en la sección 18, pero su presencia no significa que el nuevo contrato de interfaces y launcher ya esté implementado. La migración al ASGIServer previsto también permanece pendiente.

La implementación deberá mantener la matriz de compatibilidad definida en [compatibility.md](compatibility.md) y documentar las diferencias entre el objetivo arquitectónico y las capacidades realmente operativas.

## 14. Persistencia del conocimiento operativo

BMC-O puede mantener en memoria los datos necesarios durante la ejecución, pero esa memoria es temporal y no constituye el almacenamiento duradero del sistema.

**KnowledgeSource será la fuente persistente del conocimiento operativo de BMC.** Además de los perfiles de entidades y los eventos de auditoría, deberá conservar los registros de tareas y campañas, incluidas las tareas pendientes y finalizadas, sus definiciones, relaciones, parámetros, progreso y resultados.

La separación de responsabilidades será:

- **BMC-O:** responsable de la lógica de orquestación y de coordinar las operaciones sobre tareas y campañas.
- **KnowledgeSource:** responsable de persistir y recuperar el conocimiento y los registros operativos que BMC-O administra.
- **Memoria de BMC-O:** espacio temporal de ejecución para datos cargados, cachés y estructuras de trabajo; no sustituye a KnowledgeSource como almacenamiento duradero.
- **CapabilitySource:** catálogo independiente de módulos, capacidades y contratos disponibles; no es el almacén de tareas ni de campañas.

Actualmente, el almacenamiento operativo de tareas en BMC-O es en memoria. La ampliación de KnowledgeSource para persistir tareas y campañas, así como su integración con BMC-O, está pendiente. Por tanto, esta sección define el objetivo arquitectónico y no afirma que la persistencia de tareas y campañas ya esté implementada.

La definición detallada del dominio persistente y del estado de implementación se mantiene en [knowledge-source.md](knowledge-source.md).

## 15. Flujos de interacción y capacidades

Los siguientes diagramas expresan las relaciones funcionales entre los componentes de BMC. Son vistas lógicas de la arquitectura; no representan endpoints concretos, cardinalidades obligatorias ni un estado de implementación concreto. La API de CapabilitySource puede implementarse mediante HTTP.

### 15.1 Flujo extremo a extremo: consumidor, campañas, tareas y servidores

El consumidor solicita a BMC-O la creación o gestión de una campaña o de una tarea individual. BMC-O administra esos elementos y distribuye las tareas que correspondan entre las instancias BMC-S disponibles. El diagrama muestra varias instancias de BMC-S para representar la posibilidad de atención distribuida.

```mermaid
flowchart LR
    C[Consumidor]
    O[BMC-O<br/>Orquestador]
    CP[Campaña]
    T[Tarea]
    S1[BMC-S · Instancia 1]
    S2[BMC-S · Instancia 2]
    S3[BMC-S · Instancia 3]

    C -->|solicita| O
    O -->|registra y administra| CP
    O -->|registra y administra| T
    CP -.->|agrupa tareas| T
    O -->|distribuye tareas| S1
    O -->|distribuye tareas| S2
    O -->|distribuye tareas| S3
    S1 -->|reporta resultados| O
    S2 -->|reporta resultados| O
    S3 -->|reporta resultados| O
```

Una campaña representa una agrupación de tareas gestionada por BMC-O. Una tarea individual también puede solicitarse sin formar parte de una campaña. Las instancias BMC-S atienden tareas compatibles y reportan sus resultados a BMC-O; BMC-O conserva la responsabilidad de orquestación y no ejecuta los módulos de las tareas.

La cantidad de instancias BMC-S del diagrama es ilustrativa, no un límite del sistema.

### 15.2 Distribución de capacidades: CapabilitySource

CapabilitySource es el repositorio autoritativo de módulos, artefactos, capacidades y contratos de un ecosistema. BMC-O y BMC-S se conectan a la dirección, puerto y servicio configurados para esa fuente: BMC-O utiliza credenciales de administrador y BMC-S credenciales de usuario. BMC-O administra el repositorio; BMC-S consulta el catálogo y descarga los módulos que necesita.

```mermaid
flowchart TB
    CS[CapabilitySource<br/>Repositorio y API HTTP]
    O[BMC-O<br/>Administrador]
    S[BMC-S<br/>Usuario]

    O -->|administra catálogo y módulos| CS
    S -->|consulta y descarga módulos| CS
    O <-->|comunicación operativa| S
```

La relación con CapabilitySource comprende administración por BMC-O y consulta/descarga por BMC-S. La comunicación operativa entre BMC-O y BMC-S es independiente de esa fuente: CapabilitySource no asigna ni reclama tareas, no transmite órdenes y no ejecuta módulos. CapabilitySource puede residir en el mismo dispositivo que BMC-O o en otro servidor. Su definición, operaciones, roles y versionado se especifican en [capability-source.md](capability-source.md).

La compatibilidad de una tarea requiere que la identificación y la versión del módulo requerido coincidan exactamente con las disponibles en BMC-S. La definición del catálogo y del mecanismo de descubrimiento dinámico se encuentra en [capability-source.md](capability-source.md).

Estos diagramas describen el modelo arquitectónico. No implican que la persistencia de campañas y tareas en KnowledgeSource, ni todos los intercambios representados, estén implementados actualmente.

## 16. Ecosistemas BMC independientes

BMC admite múltiples ecosistemas independientes. Cada despliegue de BMC-O y sus instancias BMC-S pertenece a un ecosistema concreto. La existencia de un Orchestrator y sus servidores bajo la administración de una persona u organización no establece relación, confianza, comunicación ni intercambio de recursos con el ecosistema de otra persona u organización.

Por ejemplo, el ecosistema administrado por Daniel —su BMC-O y sus mil instancias BMC-S— es independiente del ecosistema administrado por Pablo. No existe una red BMC global ni una autoridad compartida implícita entre despliegues.

El responsable de cada ecosistema administra y distribuye a sus servidores el software y los recursos necesarios para su operación: BMC-S, módulos, datos, archivos y paquetes de configuración, incluyendo los correspondientes a BMC-O y a su CapabilitySource. La instalación, actualización y configuración de esos recursos corresponde al operador responsable del ecosistema.

## 17. Relación de BMC-S con las fuentes de conocimiento y capacidades

BMC-S no necesita conectarse a KnowledgeSource ni conocer su dirección, puerto o credenciales. La relación con KnowledgeSource corresponde exclusivamente a BMC-O, que consulta y mantiene el conocimiento persistente del ecosistema.

CapabilitySource es independiente de KnowledgeSource. BMC-O y BMC-S conocen la fuente de capacidades autoritativa de su propio ecosistema: BMC-O utiliza credenciales de administrador y BMC-S credenciales de usuario. La consulta o descarga de módulos desde CapabilitySource no implica acceso de BMC-S a KnowledgeSource.

### 17.1 Configuración del BMC-O atendido por BMC-S

En el MVP, cada instancia BMC-S atiende exclusivamente a **un BMC-O**. La configuración de este vínculo es necesaria para que BMC-S conozca el destino de su comunicación operativa. No se contempla en el MVP la administración simultánea de varios orquestadores ni la selección dinámica entre ellos.

La configuración lógica requiere, como mínimo, los siguientes datos:

- **Dirección:** dirección IPv4, IPv6 o nombre DNS del BMC-O.
- **Puerto:** puerto de la API de BMC-O.
- **Credencial:** dato de autenticación/autorización que corresponda al mecanismo de control de acceso que se defina.

La credencial es un elemento previsto del contrato de configuración, pero su formato, emisión, validación, vigencia, distribución, almacenamiento y revocación todavía no están definidos. No se debe asumir que será una contraseña, API key, JWT o token Ed25519 hasta que se adopte esa decisión.

#### Distribución mediante archivo de configuración

La experiencia administrativa prevista es:

1. El administrador de BMC-O prepara y exporta un archivo de configuración destinado a vincular servidores con ese orquestador.
2. El administrador distribuye el archivo a los usuarios/administradores de BMC-S que deban incorporarse a ese ecosistema.
3. El administrador de BMC-S importa el archivo en su instalación.
4. BMC-S valida y almacena la configuración conforme al contrato de seguridad que se defina.
5. Cuando se ejecuta `--operate`, BMC-S carga esa configuración y atiende únicamente al BMC-O indicado.

El archivo es un mecanismo de provisión de configuración; no constituye por sí mismo una autenticación ni demuestra que quien lo importa esté autorizado. La validación de credenciales y la autorización efectiva deben depender del mecanismo de control de acceso que se defina.

El formato del archivo, su extensión, esquema de serialización, mecanismo de protección de secretos, comandos concretos de exportación/importación y ubicación de almacenamiento quedan pendientes de diseño. No se fijan todavía nombres de parámetros CLI adicionales ni un formato concreto.

La configuración de pertenencia al ecosistema debe mantenerse conceptualmente separada de los parámetros generales de instalación y del estado de la instancia. `--deploy` prepara el software; la importación establece a qué BMC-O se vinculará; `--operate` carga esa configuración y pone la instancia en funcionamiento.

## 18. BMC-O — WebGUI administrativa

### 18.1 Objetivo y alcance

La WebGUI de BMC-O será la interfaz gráfica principal para observar el estado operativo del ecosistema y administrar la instancia. Su primera superficie de consulta deberá permitir conocer:

- **Servidores registrados:** instancias BMC-S que se hayan presentado ante BMC-O y estén registradas por la instancia.
- **Servidores disponibles:** servidores registrados que mantienen una sesión activa con BMC-O.
- **Tareas pendientes:** tareas registradas que todavía no han sido reclamadas para ejecución.
- **Tareas en ejecución:** tareas que han sido reclamadas y se encuentran en proceso por una instancia BMC-S.
- **Tareas finalizadas:** tareas cuya ejecución ha sido reportada como finalizada.

La condición de servidor registrado no equivale a disponibilidad. En la implementación inicial, BMC-O registra la identidad que se presenta en cada solicitud de reclamación de tareas. Esa solicitud también renueva la actividad observada del servidor. La sesión se considera activa si la última presentación ocurrió dentro de los últimos 45 segundos; después de ese umbral el servidor permanece registrado, pero se muestra como no disponible. Este registro es temporal y reside en memoria de BMC-O.

La WebGUI presenta información obtenida mediante la API administrativa. No consulta directamente las estructuras internas de BMC-O, no accede directamente a KnowledgeSource y no implementa lógica de orquestación.

### 18.2 API administrativa y control de acceso local

BMC-O dispondrá de una superficie de API administrativa destinada a los consumidores administrativos locales, entre ellos su WebGUI. Esta superficie estará bajo control de acceso local y será distinta, en cuanto a propósito y autorización, de las operaciones de API destinadas a la comunicación operativa con BMC-S.

Se contempla que la propia instancia de BMC-O genere un token durante el inicio de su proceso. El token será propio de esa instancia en ejecución, tendrá carácter efímero y será validado por la misma instancia que lo generó. La validación no dependerá de un servicio de autenticación externo.

El token constituye un mecanismo de autorización para el acceso local a la API administrativa; no representa una identidad lógica permanente de BMC-O, no sustituye la identidad criptográfica prevista para el ecosistema y no debe tratarse como una credencial persistente.

La implementación inicial genera el token al arrancar BMC-O y lo guarda en un archivo temporal dentro de un directorio privado del usuario (permisos de directorio `0700` y archivo `0600`). El servidor WebGUI, ejecutado bajo el mismo usuario local, lee ese archivo en el backend y presenta el token exclusivamente en la solicitud servidor-a-servidor. El navegador no recibe el token. BMC-O elimina el archivo al detenerse normalmente. La solución es deliberadamente local y provisional; no constituye un gestor general de secretos ni cubre terminaciones abruptas del proceso.

La ruta `GET /api/v1/admin/overview` exige el token Bearer y además rechaza conexiones cuyo origen no sea loopback. Aunque el servidor HTTP operativo de BMC-O escuche en `0.0.0.0:12221` para atender BMC-S, la ruta administrativa no admite acceso remoto. El servidor WebGUI se inicia por defecto en `127.0.0.1:12222` y solo acepta direcciones loopback; no se habilita exposición pública de la interfaz.

### 18.3 Separación de servidores y procesos

La arquitectura separará el servidor que expone la API administrativa del servidor web que entrega la WebGUI:

- **ASGIServer de BMC-O:** forma parte del proceso principal de BMC-O y expone la API de aplicación, incluida la superficie administrativa local. La instancia de BMC-O conserva la propiedad del token y realiza su validación.
- **Servidor WebGUI:** proporciona la aplicación web mediante un servidor y puerto independientes. La WebGUI actúa como cliente de la API administrativa de BMC-O y consume sus contratos para obtener la información que presenta.

Por tanto, el servidor WebGUI no sustituye al ASGIServer, no aloja la lógica administrativa de BMC-O y no se conecta directamente a sus servicios funcionales. La comunicación entre ambos se realiza a través de la API de aplicación.

La separación permite que BMC-O mantenga el control de sus servicios y de la autorización, mientras la WebGUI se despliega y opera como interfaz consumidora independiente. La ubicación concreta del servidor WebGUI y el mecanismo de comunicación local entre ambos servidores deberán quedar definidos en la configuración de despliegue. Para conservar el carácter local de la API administrativa, el diseño de referencia presupone que el servidor WebGUI se ejecuta en el mismo entorno de confianza que BMC-O y accede a la API por una dirección local.

### 18.4 Relación de componentes

```text
BMC-O — Proceso principal
├── Application Core
├── Application API
│   └── API administrativa
│       └── Token efímero generado y validado por BMC-O
├── ASGIServer
│   └── Expone la API de aplicación
└── Servicios BMC-O
    ├── Registro y estado de servidores
    └── Gestión y estado de tareas

Servidor WebGUI — Servicio/proceso independiente
└── WebGUI
    └── Cliente de la API administrativa de BMC-O
        └── Presenta servidores y tareas
```

Este esquema expresa límites de responsabilidad. No prescribe todavía una tecnología concreta para el servidor WebGUI, el protocolo de entrega del token ni el mecanismo de comunicación entre procesos.

### 18.5 Estado de implementación

La primera implementación funcional de la interfaz administrativa de BMC-O está disponible en `bmc_o.py` y `webgui.py`. Incluye el endpoint administrativo local, token efímero, servidor WebGUI independiente en otro puerto, actualización automática del panel cada tres segundos y vistas de servidores y tareas. En esta prueba rápida, ambos servidores utilizan `ThreadingHTTPServer` de la biblioteca estándar de Python; la migración de la API de BMC-O al ASGIServer previsto en la arquitectura permanece pendiente. La información se mantiene en memoria: no se integra todavía con KnowledgeSource. El registro de servidores se basa en la identidad declarada en las solicitudes de reclamación y no constituye autenticación criptográfica de BMC-S.


### 18.6 Registro explícito de instancias BMC-S e información de país

BMC-S puede realizar un registro explícito ante BMC-O mediante la opción de ejecución `--register`. Esta operación es opt-in: sin esa opción, BMC-S conserva el flujo operativo anterior y no transmite metadatos adicionales de inventario.

Durante el registro:

- BMC-S declara su identificación y el sistema operativo mediante `platform.system()` y `platform.release()`.
- BMC-O obtiene la dirección IP del par TCP. Si la conexión llega a través de un proxy configurado explícitamente en `BMC_TRUSTED_PROXIES`, puede resolver la IP de origen mediante `X-Forwarded-For`; ignora esa cabecera para pares que no pertenezcan a una red proxy configurada. En un túnel local, el operador debe configurar únicamente la dirección/red del proceso proxy que controla.
- BMC-O conserva la IP y los metadatos declarados en el registro en memoria. No mantiene historial de direcciones ni historial geográfico.
- El registro devuelve la dirección observada para confirmación. La IP no se utiliza como identidad ni como mecanismo de autenticación.

La determinación de país es opcional y utiliza el servicio externo IPinfo Lite. El operador configura el token mediante la variable de entorno `BMC_IPINFO_TOKEN`, disponible exclusivamente en BMC-O. Durante el registro explícito, BMC-O consulta por HTTPS el endpoint `https://api.ipinfo.io/lite/{ip}` y consume los campos `country_code` y `country`. La consulta solo se realiza para direcciones IP globales. La IP se transmite a IPinfo, por lo que el operador debe considerar las condiciones de privacidad y tratamiento de datos del proveedor. El token no se envía a BMC-S ni al navegador de la WebGUI.

La consulta tiene un timeout acotado y un límite de tamaño de respuesta. Si el token no está configurado, el proveedor falla o la respuesta no cumple el contrato esperado, BMC-O omite la geolocalización y continúa el registro y la orquestación sin bloquearlos. La bandera mostrada en WebGUI corresponde al código de país devuelto por el proveedor y no representa una ubicación precisa.

La WebGUI presenta identificación, sesión, IP observada, bandera/nombre de país cuando la base local resuelve el dato y sistema operativo declarado. Los datos se mantienen en memoria y se pierden al reiniciar BMC-O. El registro no constituye autenticación criptográfica: las solicitudes de registro no están autenticadas en el MVP y los metadatos del sistema operativo son declarativos.

Ejemplo de registro explícito:

```sh
python3 bmc_s.py --register
```

Para activar la resolución de país, configura el token que hayas obtenido de IPinfo:

```sh
export BMC_IPINFO_TOKEN="tu_token_de_ipinfo"
# Solo si BMC-O recibe conexiones desde un proxy controlado:
export BMC_TRUSTED_PROXIES=127.0.0.1/32,::1/128
python3 bmc_o.py
```

El token debe inyectarse en el entorno del proceso y no guardarse en el repositorio ni incluirse en argumentos visibles del proceso. Si no se configura, BMC-O deshabilita únicamente la resolución de país y continúa su ejecución normal.
