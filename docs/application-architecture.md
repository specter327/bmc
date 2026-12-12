# Arquitectura de aplicación e interfaces BMC

## 1. Nomenclatura

- **BMC-O:** BMC Orchestrator.
- **BMC-S:** BMC Server.

BMC-O y BMC-S son aplicaciones diferenciadas que comparten criterios de composición, ciclo de vida e integración de interfaces. Sus objetivos operativos y sus interfaces de usuario no son idénticos.

Este documento establece la dirección arquitectónica y los contratos de composición previstos. No implica que todos los componentes descritos estén implementados o disponibles en la versión actual.

## 2. Modelo general de aplicación

BMC adoptará en gran medida la arquitectura y composición de Atlas, desarrollado en T-Shell. La referencia se utiliza por su enfoque de aplicaciones operadas como servicios, con interacción local y remota a través de interfaces híbridas y modos de operación automáticos o manuales.

La composición conceptual de cada aplicación se organiza en cuatro áreas:

1. **Núcleo de aplicación (Application Core).**
2. **Plataforma de interfaces (Interface Platform).**
3. **Plataforma de servicios (Services Platform).**
4. **Sistema de API y consumidores externos (API and External Consumers).**

Estas áreas son límites de responsabilidad y composición. No obligan a que cada una sea un proceso independiente.

### 2.1 Núcleo de aplicación

El núcleo constituye el punto de composición de la aplicación. Es responsable de integrar las plataformas, resolver dependencias y mantener el contexto de ejecución.

El núcleo no debe absorber la implementación funcional de cada interfaz o servicio. Debe proporcionar el entorno común en el que esos componentes se registran, inicializan y operan.

### 2.2 Plataforma de interfaces

La plataforma de interfaces administra las interfaces disponibles en la aplicación y su ciclo de vida dentro de la instancia.

Una interfaz es un punto de interacción con la aplicación. Puede ser local o remota, interactiva o automatizada, según su naturaleza y el componente que la exponga.

La plataforma debe permitir que las interfaces se desarrollen y evolucionen de forma independiente, sin duplicar la lógica funcional de los servicios.

### 2.3 Plataforma de servicios

La plataforma de servicios integra los componentes funcionales de la aplicación. Administra su composición, dependencias, inicialización, arranque y detención.

Los servicios deben mantener separadas sus responsabilidades funcionales de las representaciones de interfaz y de los mecanismos de exposición HTTP.

### 2.4 Sistema de API y consumidores externos

El sistema de API expone contratos de interacción para consumidores externos autorizados.

Las API son una superficie de integración, no una segunda implementación de la lógica funcional. Deben delegar en los servicios correspondientes y respetar los mismos límites de autorización y ciclo de vida.

Los consumidores externos pueden ser otras aplicaciones, herramientas administrativas o clientes autorizados.

## 3. BMC-O — BMC Orchestrator

### 3.1 Orientación operativa

BMC-O está orientado a operar como aplicación de infraestructura en servidores. Su experiencia principal será gráfica, mediante WebGUI.

La WebGUI podrá exponerse a través de Internet cuando el despliegue lo requiera. En ese caso, el acceso deberá estar protegido por los mecanismos de autenticación, autorización y controles de acceso que correspondan al entorno. La exposición pública no se considera un requisito por defecto ni sustituye el endurecimiento del servidor.

### 3.2 Interfaces

| Interfaz | Responsabilidad |
|---|---|
| CLI | Entrada local de comandos básicos y selección de modos de ejecución. |
| WebGUI | Experiencia gráfica principal para administración y operación. |
| ExecutionParametersInterface | Interpreta los parámetros de ejecución del proceso y determina el modo solicitado. |

La CLI de BMC-O se limita a las operaciones básicas de arranque, ayuda y selección de interfaz. No constituye una interfaz alternativa para replicar todas las funciones de la WebGUI.

## 4. BMC-S — BMC Server

### 4.1 Orientación operativa

BMC-S está orientado a una experiencia de comandos en terminal. La interacción principal se realizará mediante CLI.

Podrá ofrecer una WebGUI de alcance local cuando el entorno y el despliegue lo requieran. Esta posibilidad se entiende como una interfaz local de presentación y administración, no como una exigencia de exposición pública.

### 4.2 Interfaces

| Interfaz | Responsabilidad |
|---|---|
| CLI | Interacción principal mediante terminal y operaciones básicas. |
| ExecutionParametersInterface | Interpreta los parámetros de ejecución del proceso y determina el modo solicitado. |
| WebGUI local (opcional) | Presentación gráfica local, cuando se integre y habilite expresamente. |

La WebGUI local opcional no cambia la orientación principal de BMC-S ni implica que el servicio deba exponerse a redes externas.

## 5. Parámetros de ejecución

BMC-O y BMC-S compartirán un contrato reducido de parámetros de ejecución. El contrato se limita a operaciones básicas del ciclo de vida y selección de interfaces.

| Parámetro | Propósito |
|---|---|
| `--help` | Mostrar ayuda y uso del ejecutable. |
| `--deploy` | Desplegar los recursos de software de la aplicación. |
| `--operate` | Operar una instalación existente. |
| `--retract` | Replegar los recursos de software desplegados. |
| `--interface-<name>` | Seleccionar una interfaz registrada por nombre. |

### 5.1 ExecutionParametersInterface

`ExecutionParametersInterface` es el punto de entrada para interpretar los parámetros del ejecutable. Su responsabilidad consiste en identificar y validar la operación solicitada y entregar esa decisión al mecanismo de composición o ciclo de vida correspondiente.

No debe contener la implementación funcional de `deploy`, `operate` o `retract`, ni implementar las funciones propias de las interfaces seleccionables.

### 5.2 Reglas del contrato

- `--help` muestra la ayuda y finaliza sin iniciar una instancia operativa.
- `--deploy`, `--operate` y `--retract` son modos distintos y mutuamente excluyentes.
- `--interface-<name>` selecciona una interfaz existente y registrada; no instala ni crea interfaces.
- Un nombre de interfaz desconocido debe producir un error explícito.
- La selección de una interfaz no debe confundirse con el despliegue del software.
- La semántica exacta de cada operación debe ser uniforme entre BMC-O y BMC-S, aunque los recursos que cada aplicación despliegue sean distintos.
- La ayuda debe reflejar únicamente los parámetros e interfaces realmente disponibles en la versión ejecutada.

Ejemplos de invocación:

```sh
./bmc-o --help
./bmc-o --deploy
./bmc-o --operate
./bmc-o --retract
./bmc-o --interface-cli
./bmc-o --interface-webgui

./bmc-s --help
./bmc-s --deploy
./bmc-s --operate
./bmc-s --retract
./bmc-s --interface-cli
./bmc-s --interface-webgui
```

Los ejemplos muestran el contrato objetivo. La disponibilidad efectiva de cada interfaz depende de que esté implementada, registrada y habilitada en el despliegue correspondiente.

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

## 9. Estructura del código de aplicación

BMC-O y BMC-S mantendrán una estructura de código semejante. La nomenclatura concreta de los directorios y ejecutables distinguirá a cada aplicación:

```text
bmc-X/
 bmc-x.py                 <- Entrypoint
 launcher.py              <- Launcher
 src/
   app.py
   interfaces/
     cli.py
     webgui.py
     execution_parameters.py
     api_client.py
   services/
     application/
       instance/
       storage/
       ...
     bmcx/
       ...
```

Donde `X` representa `O` o `S`; por tanto, la estructura se materializa como `bmc-o/` y `bmc-s/`, con sus respectivos entrypoints `bmc-o.py` y `bmc-s.py`.

### 9.1 Responsabilidad de los elementos principales

- **Entrypoint (`bmc-x.py`):** punto de entrada ejecutable de la aplicación. Transfiere el control al launcher.
- **Launcher (`launcher.py`):** coordina la preparación inicial y el mecanismo de arranque de la aplicación, delegando la composición en el núcleo.
- **Application (`src/app.py`):** define la composición de la aplicación concreta y conecta el núcleo con sus interfaces y servicios.
- **Interfaces (`src/interfaces/`):** agrupa los adaptadores de interacción. `cli.py`, `webgui.py`, `execution_parameters.py` y `api_client.py` son los módulos previstos para esas superficies; su presencia efectiva dependerá de la implementación de cada aplicación.
- **Application services (`src/services/application/`):** agrupa servicios de infraestructura y ciclo de vida de la aplicación, por ejemplo los relacionados con instancia y almacenamiento.
- **BMC-specific services (`src/services/bmcx/`):** agrupa los servicios propios de BMC-O o BMC-S que no pertenecen al conjunto genérico de servicios de aplicación.

La estructura es una plantilla arquitectónica común, no una obligación de crear módulos vacíos ni de mantener idéntico el contenido de ambas aplicaciones. Los servicios y las interfaces se incorporarán según las responsabilidades reales de cada componente.

### 9.2 Herencia del núcleo composicional

El núcleo composicional de BMC-O y BMC-S tendrá como base **T-Shell Core**:

- [T-Shell Core Library](https://github.com/specter327/t-shell-core-library)

Esta herencia define la referencia para el mecanismo central de composición de aplicaciones, integración de plataformas y servicios, y administración de su contexto de ejecución. BMC conservará sus propias definiciones de aplicación y sus contratos específicos; la referencia no implica que todo el código de T-Shell Core se copie ni que todas sus capacidades se adopten automáticamente.

### 9.3 Herencia de la estructura de aplicación

La organización de la aplicación y la distribución de sus componentes tomarán como referencia **T-Shell Atlas y Echo**, dentro del entorno de desarrollo T-Shell:

- [T-Shell Development — tests/11](https://github.com/specter327/t-shell-development/tree/main/tests/11/)
- [Atlas](https://github.com/specter327/t-shell-development/tree/main/tests/11/atlas)
- [Echo](https://github.com/specter327/t-shell-development/tree/main/tests/11/echo)

Atlas y Echo se utilizan como referencias de estructura y organización arquitectónica. La adaptación a BMC debe respetar la separación entre entrypoint, launcher, aplicación, interfaces y servicios, sin asumir que las implementaciones o responsabilidades específicas de Atlas/Echo se trasladan literalmente a BMC.

## 10. Referencia arquitectónica

La referencia principal para esta composición es el desarrollo de T-Shell, particularmente Atlas y sus contratos de interfaz, servicios y ciclo de vida:

- [T-Shell Development](https://github.com/specter327/t-shell-development)
- [Atlas — Application Interface](https://github.com/specter327/t-shell-development/blob/main/tests/11/atlas/docs/atlas_application_interface.md)
- [Atlas — Lifecycle](https://github.com/specter327/t-shell-development/blob/main/tests/11/atlas/docs/lifecycle.md)
- [Atlas — Services](https://github.com/specter327/t-shell-development/blob/main/tests/11/atlas/docs/services.md)

BMC adopta esta arquitectura como base de composición y organización. Los contratos y servicios concretos de Atlas no se consideran automáticamente parte de BMC: cada integración deberá responder a las responsabilidades y necesidades de BMC-O o BMC-S.

## 10. Estructura de código de las aplicaciones

BMC-O y BMC-S adoptarán una organización de código semejante. La estructura física de cada aplicación seguirá una separación entre el punto de entrada, el lanzamiento y composición de la aplicación, las interfaces y los servicios.

La estructura de referencia es:

```text
bmc-X/
 bmc-x.py                 # Entrypoint
 launcher.py               # Launcher
 src/
   app.py                  # Composición de la aplicación
   interfaces/
     cli.py
     webgui.py
     execution_parameters.py
     api_client.py
   services/
     application/
       instance/
       storage/
       ...
     bmcx/
       ...
```

La notación `bmc-X` y `bmc-x.py` representa la aplicación concreta correspondiente:

- BMC-O: directorio y ejecutable propios de BMC Orchestrator.
- BMC-S: directorio y ejecutable propios de BMC Server.

La estructura es una referencia organizativa compartida, no implica que ambos componentes deban contener exactamente las mismas interfaces o servicios. Cada aplicación incorporará únicamente los componentes que correspondan a sus responsabilidades y plataformas objetivo.

### 10.1 Punto de entrada y launcher

- **Entrypoint (`bmc-x.py`):** punto de entrada ejecutable de la aplicación. Su responsabilidad debe mantenerse reducida y delegar el control al launcher.
- **Launcher (`launcher.py`):** coordina el modo de ejecución solicitado y el inicio del proceso de composición de la aplicación.
- **Application (`src/app.py`):** define la composición de la aplicación, integrando el núcleo, las plataformas de interfaces y los servicios que correspondan.

La interpretación de parámetros de ejecución se mantiene en `ExecutionParametersInterface`, conforme al contrato definido en este documento. La separación entre entrypoint, launcher y composición evita concentrar el ciclo de vida y la construcción de la aplicación en un único archivo.

### 10.2 Interfaces

El paquete `src/interfaces/` agrupa los adaptadores de interacción de la aplicación:

- `cli.py`: interfaz de línea de comandos.
- `webgui.py`: interfaz gráfica web, cuando esté disponible para la aplicación.
- `execution_parameters.py`: interpretación y validación de los parámetros de ejecución.
- `api_client.py`: cliente para consumir API de otros componentes o servicios cuando corresponda.

La presencia de un módulo en el esquema no significa que deba estar implementado, habilitado o expuesto en todas las aplicaciones. En particular, la disponibilidad de WebGUI y de clientes API dependerá de la composición concreta y de los contratos de integración.

### 10.3 Servicios

El paquete `src/services/` separa los servicios por dominio de responsabilidad:

- `application/`: servicios transversales asociados a la aplicación y a su instancia, por ejemplo `instance/` y `storage/`.
- `bmcx/`: servicios propios del componente concreto, donde `bmcx` representa BMC-O o BMC-S según la aplicación.

Los subdirectorios mostrados son ilustrativos y podrán ampliarse conforme se definan los servicios. La organización debe conservar la separación entre servicios de aplicación reutilizables y servicios específicos de BMC-O o BMC-S.

## 11. Herencia arquitectónica

La arquitectura de BMC toma como referencias dos niveles de T-Shell, con responsabilidades diferenciadas:

### 11.1 T-Shell Core

El núcleo composicional de BMC se basará en **T-Shell Core**, cuya referencia es:

- [T-Shell Core Library](https://github.com/specter327/t-shell-core-library)

Esta referencia corresponde al modelo de composición del núcleo de aplicación. BMC-O y BMC-S mantendrán sus propias composiciones, servicios e interfaces sobre ese fundamento común.

### 11.2 T-Shell Atlas y Echo

La estructura de aplicación y su organización se basarán en los desarrollos **Atlas y Echo** incluidos en:

- [T-Shell Development — tests/11](https://github.com/specter327/t-shell-development/tree/main/tests/11/)

Estas referencias orientan la organización de la aplicación, la separación de interfaces y servicios y la integración de sus componentes. La adopción se realizará conforme a las necesidades y contratos de BMC; no implica copiar indiscriminadamente todos los componentes de Atlas o Echo ni asumir que ya están integrados en BMC.

## 12. Estado de esta especificación

Este documento registra la dirección arquitectónica acordada. No declara implementadas las plataformas de interfaces, los ciclos de vida, la WebGUI, SCIC-Framework ni SCIC-CLI dentro de BMC.

La implementación deberá mantener la matriz de compatibilidad definida en [compatibility.md](compatibility.md) y documentar las diferencias entre el objetivo arquitectónico y las capacidades realmente operativas.
