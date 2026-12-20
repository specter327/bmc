# Terminología de BMC

Este documento establece el vocabulario conceptual de BMC. Las definiciones describen el significado de cada término dentro de la arquitectura y delimitan sus responsabilidades.

## Términos

### BMC

**Botnet Modular Centralizada.**

### Módulo

Operación ejecutable como unidad individual y sin estado (*stateless*). Es una unidad funcional compuesta por código y datos.

El módulo representa **la capacidad**: define qué se puede hacer y proporciona la implementación de cómo hacerlo.

### Tarea

Unidad individual de operación. Es una unidad lógica compuesta por datos.

La tarea define **qué hay que hacer** e identifica internamente el módulo que debe utilizarse para realizar la operación.

### Campaña

Unidad lógica que agrupa un conjunto de tareas bajo un mismo objetivo.

La campaña define qué conjunto de tareas debe realizarse como parte de ese objetivo. No constituye por sí misma una unidad de ejecución para los servidores.

### Generador

Entidad lógica que produce una tarea o una campaña.

Es la fuente de ingreso de operaciones al ecosistema. En el uso habitual, corresponde al usuario o consumidor que solicita el trabajo.

### Servidor (BMC-S)

Entidad funcional que ejecuta tareas dispuestas por un orquestador. Comprende código y hardware.

El servidor atiende y ejecuta tareas individuales. No necesita comprender el concepto de campaña ni administrar su agrupación lógica; recibe tareas para su ejecución.

### Orquestador (BMC-O)

Entidad funcional que asigna tareas a los servidores disponibles, basándose en las tareas pendientes, independientemente de que pertenezcan o no a una campaña.

El orquestador administra la distribución y coordinación de las tareas dentro de su ecosistema.

### Fuente de Conocimiento (KnowledgeSource, KS)

Almacenamiento autoritativo de la información relativa a:

- Tareas.
- Campañas.
- Servidores.
- Generadores.
- Fuente de Capacidad.

En la práctica, se materializa como un servidor de base de datos SQL (PostgreSQL) protegido.

Es la fuente de verdad persistente para el orquestador. Únicamente el orquestador la administra y controla. Su acceso se realiza exclusivamente a través del orquestador; los servidores BMC-S no se conectan directamente ni necesitan conocerla.

### Fuente de Capacidad (CapabilitySource, CS)

Almacenamiento autoritativo de los módulos.

En la práctica, se materializa como un servicio HTTP con una base de datos NoSQL utilizada como repositorio.

Es la fuente de verdad de los módulos para el orquestador y sus servidores. Únicamente el orquestador la administra y controla; el orquestador y los servidores autorizados pueden acceder a ella conforme a sus respectivos permisos.

### Identidad

Modelo de identificación de entidades de BMC compuesto por una **identidad lógica UUIDv7** y una **identidad criptográfica Ed25519**. La identidad lógica identifica a la entidad; la identidad criptográfica permite demostrar el control de una clave privada y verificar firmas. La identidad, por sí sola, no concede autorización ni pertenencia a un ecosistema.

### Ecosistema BMC

Dominio lógico que comprende el conjunto de:

- Un orquestador.
- Uno o varios servidores.
- Una Fuente de Conocimiento.
- Una Fuente de Capacidad.

La existencia de una entidad válida no implica que esté autorizada para pertenecer a un ecosistema. El orquestador no obedece a ningún otro orquestador ni servidor, y el ecosistema no permite la incorporación abierta de servidores: su integración requiere autorización expresa.

En la práctica, la autorización de servidores puede implementarse mediante claves precompartidas rotables.

## Principios de interpretación

- **Módulo y tarea no son equivalentes:** el módulo define una capacidad ejecutable; la tarea especifica una operación concreta que utiliza esa capacidad.
- **Tarea y campaña no son equivalentes:** una tarea es una unidad individual de operación; una campaña agrupa tareas bajo un objetivo común.
- **El servidor ejecuta tareas:** no necesita conocer ni administrar la estructura de campañas.
- **El orquestador coordina la ejecución:** asigna tareas pendientes a los servidores disponibles.
- **KnowledgeSource y CapabilitySource tienen responsabilidades distintas:** la primera conserva el conocimiento operativo persistente; la segunda conserva los módulos.
- **Cada ecosistema es un dominio independiente:** la pertenencia de servidores requiere autorización del ecosistema correspondiente.
