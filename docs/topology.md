# Topología de BMC

## Estructura del MVP

La topología lógica del MVP se compone de:

- **1 Orquestador (BMC-O)**.
- **1 KnowledgeSourceService**, integrado en la composición de BMC-O y respaldado por PostgreSQL.
- **1 CapabilitySourceService**, integrado en la composición de BMC-O y propietario del repositorio local de módulos.
- **N Servidores (BMC-S)**.

KnowledgeSourceService y CapabilitySourceService son servicios funcionales de BMC-O, no procesos ni dispositivos independientes. Ambos exponen sus operaciones mediante routers/API que se montan en el ASGIServer común de BMC-O. El ASGIServer es el servidor HTTP de la aplicación; no existe un servidor HTTP separado para cada fuente.

PostgreSQL es el backend de persistencia de KnowledgeSource. Puede ejecutarse localmente o en un servidor de base de datos remoto según la configuración, pero no constituye otra instancia BMC ni altera la composición de servicios de BMC-O.

CapabilitySource mantiene su repositorio dentro de la instalación de BMC-O durante el MVP. No se despliega en otro dispositivo ni requiere dirección o puerto propios.

## Diagrama de la topología del MVP

```text
                 BMC-O
  +--------------------------------------+
  | Application Core / Services Platform |
  |                                      |
  |  KnowledgeSourceService              |
  |  CapabilitySourceService              |
  |  TaskOrchestratorService              |
  |  ServerOrchestratorService            |
  |               |                      |
  |        Application API               |
  |               |                      |
  |           ASGIServer                 |
  +---------------+----------------------+
                  |
          +-------+-------+
          |               |
      PostgreSQL       N BMC-S
   (KnowledgeSource)  (servidores)
```

El diagrama representa límites lógicos. PostgreSQL es el almacenamiento externo de KnowledgeSource; BMC-S se comunica con la API de BMC-O. CapabilitySource permanece dentro de la instalación de BMC-O y sus rutas forman parte del ASGIServer de la aplicación.

## Escalabilidad de orquestación: dirección futura

Además de la escalabilidad horizontal de BMC-S y de la escalabilidad funcional mediante módulos, BMC contempla una tercera dimensión: **la escalabilidad de orquestación**.

La dirección arquitectónica futura permitirá desplegar múltiples instancias BMC-O dentro de un mismo ecosistema, conectadas a una KnowledgeSource compartida y a una CapabilitySource compartida o externalizada. Esto supondría evolucionar la ubicación local de CapabilitySource definida para el MVP; no forma parte de la topología actual.

- **BMC-O:** varias instancias podrán atender solicitudes y distribuir la carga de coordinación y orquestación.
- **KnowledgeSource:** será la fuente persistente y autoritativa compartida del conocimiento operativo del ecosistema, incluidos tareas, campañas, estados y resultados.
- **CapabilitySource:** será la fuente autoritativa compartida del catálogo de módulos, capacidades y contratos.
- **BMC-S:** el ecosistema podrá incorporar múltiples servidores que ejecuten las tareas asignadas por BMC-O.

Esta dirección no establece una jerarquía entre las instancias BMC-O ni define todavía cómo se distribuirán responsabilidades, solicitudes o conjuntos de servidores entre ellas. Tampoco implica que las instancias deban coordinarse directamente entre sí: el modelo de referencia es que operen sobre las fuentes compartidas y respeten sus contratos.

### Diagrama conceptual futuro

```text
          KnowledgeSource
                 |
          CapabilitySource
                 |
          +------+------+
          |             |
        BMC-O 01      BMC-O 02
          |             |
          +------+------+
                 |
          N instancias BMC-S
```

El diagrama expresa una relación lógica con fuentes compartidas. No prescribe conexiones físicas, protocolos, balanceadores ni una distribución concreta de servidores entre orquestadores.

### Requisitos y cuestiones pendientes

La operación concurrente de múltiples BMC-O requiere resolver, como mínimo:

1. **Reclamación atómica de tareas:** KnowledgeSource debe garantizar que una tarea pendiente solo pueda ser reclamada por un orquestador y servidor, evitando asignaciones duplicadas.
2. **Concurrencia y consistencia:** las transiciones de estado, los reportes de resultados y las operaciones sobre campañas deben conservar sus invariantes aunque lleguen solicitudes simultáneas desde distintas instancias BMC-O.
3. **Capacidad de KnowledgeSource:** el almacenamiento compartido puede convertirse en un cuello de botella. Su capacidad de conexiones, transacciones, índices y consultas deberá evaluarse bajo carga.
4. **Disponibilidad y recuperación:** deberá definirse cómo se recuperan las operaciones incompletas y cómo continúa la atención cuando una instancia BMC-O deja de estar disponible.
5. **Distribución de carga:** queda pendiente decidir si todas las instancias BMC-O serán equivalentes y atenderán cualquier parte del ecosistema, o si se especializarán por subconjuntos de servidores o tareas.

La incorporación de múltiples BMC-O no garantiza por sí sola escalabilidad: la capacidad final dependerá también de KnowledgeSource, CapabilitySource, la frecuencia de comunicación y los contratos de concurrencia.

## Dimensiones de escalabilidad

BMC distingue conceptualmente tres dimensiones independientes:

- **Escalabilidad horizontal (BMC-S):** añadir servidores incrementa la capacidad potencial de ejecución concurrente.
- **Escalabilidad funcional (módulos):** añadir módulos amplía las clases de operaciones que el ecosistema puede realizar.
- **Escalabilidad de orquestación (BMC-O):** añadir instancias de orquestación permite distribuir la carga de coordinación y atención de solicitudes.

Estas dimensiones pueden evolucionar de manera independiente. La cantidad de componentes de un despliegue concreto dependerá de la carga, los requisitos operativos y la capacidad de las fuentes compartidas.

## Estado de esta dirección

La topología del MVP es un BMC-O que contiene los servicios KnowledgeSourceService y CapabilitySourceService, respaldado por PostgreSQL para la persistencia de KnowledgeSource, y N BMC-S. CapabilitySource es local a BMC-O. La operación de múltiples BMC-O sobre fuentes compartidas es una dirección arquitectónica futura documentada, no una capacidad implementada ni un requisito del MVP.
