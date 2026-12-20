# Topología de BMC

## Estructura actual

La topología actualmente implementada y utilizada como referencia para el MVP se compone de:

- **1 Orquestador (BMC-O)**.
- **1 Fuente de Conocimiento (KnowledgeSource)**.
- **1 Fuente de Capacidad (CapabilitySource)**.
- **N Servidores (BMC-S)**.

KnowledgeSource y CapabilitySource se relacionan con el Orquestador. El Orquestador mantiene la comunicación operativa con una o varias instancias BMC-S.

## Diagrama de la topología actual

```text
 K.S   C.S
    \\ /
     |
 Orquestador <-> N Servidor(es)
```

## Escalabilidad de orquestación: dirección futura

Además de la escalabilidad horizontal de BMC-S y de la escalabilidad funcional mediante módulos, BMC contempla una tercera dimensión: **la escalabilidad de orquestación**.

La dirección arquitectónica futura permitirá desplegar múltiples instancias BMC-O dentro de un mismo ecosistema, conectadas a una KnowledgeSource y una CapabilitySource compartidas.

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

La topología de un BMC-O, una KnowledgeSource, una CapabilitySource y N BMC-S corresponde al modelo actual y al alcance del MVP. La operación de múltiples BMC-O sobre fuentes compartidas es una dirección arquitectónica futura documentada, no una capacidad implementada ni un requisito del MVP.
