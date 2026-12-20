# Terminología de BMC

Este documento establece el vocabulario conceptual de BMC. Las definiciones describen el significado de cada término dentro de la arquitectura y delimitan sus responsabilidades.

## Términos

### BMC

**Botnet Modular Centralizada.**

### Módulo (Module)

Operación ejecutable como unidad individual y sin estado (*stateless*). Es una unidad funcional compuesta por código y datos.

En la implementación Python, un módulo se distribuye y organiza como un paquete: un directorio que contiene `__init__.py` como interfaz pública y los archivos auxiliares que necesite. El paquete expone una implementación que cumple el contrato canónico `ModuleContract`; esa implementación declara sus metadatos y esquemas DataValue mediante `CAPABILITY`.

El módulo representa **la capacidad**: define qué se puede hacer y proporciona la implementación de cómo hacerlo.

### Contrato de módulo (ModuleContract)

Contrato de implementación que identifica los paquetes Python que pueden ser descubiertos como módulos BMC. Define los métodos `execute`, `verify_parameters` y `verify_results`, que la implementación concreta debe proporcionar. La declaración `CAPABILITY` contiene identificación, versión, nombre, descripción y esquemas de parámetros y resultados.

`CapabilityModule` es la representación descriptiva que CapabilitySource construye a partir de esa declaración; no es un segundo contrato ejecutable ni sustituye al paquete.

### Tarea (Task)

Unidad individual de operación. Es una unidad lógica compuesta por datos.

Cada tarea identifica el módulo y la versión exacta requeridos, así como los parámetros de operación, el estado y, cuando existan, los resultados. Su identificación es única y se genera al crearla.

Una tarea puede ser independiente o pertenecer a una campaña. Cuando pertenece a una campaña, contiene obligatoriamente `campaign_identification` como identificador de correlación. Cuando es independiente, ese atributo es nulo.

La tarea define **qué hay que hacer** e identifica internamente el módulo que debe utilizarse para realizar la operación.

### Campaña (Campaign)

Unidad lógica que agrupa tareas individuales bajo un mismo objetivo.

Contiene:
- Nombre.
- Descripción.
- Identificación única, aleatoria y generada al crear la campaña.
- Lista de objetos `Task` individuales vinculados a ella.

Cada tarea de la lista debe referenciar la identificación de su campaña. La campaña agrupa y correlaciona las tareas, pero no constituye por sí misma una unidad de ejecución para los servidores.

### Identidad (Identity)

Responde a **quién es** una entidad. Se compone de:
- Identidad lógica UUIDv7, que identifica de forma estable a la entidad.
- Identidad criptográfica Ed25519, representada por la clave pública asociada. La clave privada permanece bajo control de su titular.

La identidad, por sí sola, no concede autorización ni pertenencia a un ecosistema.

### Perfil (Profile)

Describe **cómo es** una entidad. Comprende los perfiles de software, hardware y red. Los valores no disponibles deben representarse explícitamente mediante `UNKNOWN` cuando corresponda.

### Rol (Role)

Describe **qué rol cumple** una entidad BMC. Solo admite:
- `ORCHESTRATOR`: entidad que desempeña la función BMC-O.
- `SERVER`: entidad que desempeña la función BMC-S.

Estos valores clasifican entidades; no representan permisos de acceso. Los roles `admin` y `user` de CapabilitySource pertenecen al modelo de autorización de ese servicio y son independientes de `Entity.role`.

### Entidad (Entity)

Representa un sujeto dentro del ecosistema BMC y debe contener obligatoriamente los tres componentes:
- **Identity:** quién es.
- **Profile:** cómo es.
- **Role:** qué rol cumple.

Una entidad incompleta no es válida.

### Generador

Entidad lógica que produce una tarea o una campaña.

Es la fuente de ingreso de operaciones al ecosistema. En el uso habitual, corresponde al usuario o consumidor que solicita el trabajo. Su modelo específico se definirá cuando se incorpore al dominio.

### Servidor (BMC-S)

Entidad funcional con rol `SERVER` que atiende y ejecuta tareas individuales dispuestas por un orquestador. No necesita comprender el concepto de campaña ni administrar su agrupación lógica; recibe tareas para su ejecución.

### Orquestador (BMC-O)

Entidad funcional con rol `ORCHESTRATOR` que asigna tareas pendientes a los servidores disponibles, independientemente de que pertenezcan o no a una campaña. Administra la distribución y coordinación de las tareas dentro de su ecosistema.

### Fuente de Conocimiento (KnowledgeSource, KS)

Almacenamiento autoritativo y persistente de la información relativa a:
- Entidades y sus identidades, roles y perfiles.
- Tareas y sus parámetros, estados y resultados.
- Campañas y sus relaciones con las tareas.
- Servidores, generadores y eventos de auditoría.

En la práctica, se materializa como un servidor PostgreSQL protegido. Es la fuente de verdad persistente para el orquestador. Únicamente BMC-O la administra y controla; BMC-S no se conecta directamente ni necesita conocerla.

### Fuente de Capacidad (CapabilitySource, CS)

Repositorio autoritativo de los paquetes de módulos y sus metadatos/contratos. En la implementación local actual, CapabilitySource descubre paquetes Python instalados mediante importación dinámica y construye un catálogo descriptivo.

BMC-O administra la fuente; BMC-O y los servidores autorizados pueden acceder conforme a sus respectivos permisos. Los roles de acceso `admin` y `user` son propios de CapabilitySource y no amplían `Entity.role`.

### Ecosistema BMC

Dominio lógico que comprende un orquestador, uno o varios servidores, una Fuente de Conocimiento y una Fuente de Capacidad.

La existencia de una entidad válida no implica que esté autorizada para pertenecer a un ecosistema. Cada ecosistema es independiente y requiere autorización expresa para incorporar servidores.

## Principios de interpretación

- **Módulo y tarea no son equivalentes:** el módulo define una capacidad ejecutable; la tarea especifica una operación concreta que utiliza esa capacidad.
- **Tarea y campaña no son equivalentes:** una tarea es una unidad individual de operación; una campaña agrupa tareas bajo un objetivo común.
- **La relación campaña-tarea es explícita:** la campaña contiene las tareas y cada tarea perteneciente a ella conserva su `campaign_identification` de correlación.
- **Entity siempre está completa:** Identity, Profile y Role son obligatorios.
- **Role no es autorización:** `ORCHESTRATOR` y `SERVER` clasifican entidades; `admin` y `user` regulan el acceso a CapabilitySource.
- **El servidor ejecuta tareas:** no necesita conocer ni administrar la estructura de campañas.
- **KnowledgeSource y CapabilitySource tienen responsabilidades distintas:** la primera conserva el conocimiento operativo persistente; la segunda conserva los paquetes de módulos y su catálogo.
- **Cada ecosistema es un dominio independiente:** la pertenencia de servidores requiere autorización del ecosistema correspondiente.
