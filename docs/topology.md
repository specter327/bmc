# Topología de BMC

## Estructura

La topología de un ecosistema BMC se compone de:

- **1 Orquestador (BMC-O)**.
- **1 Fuente de Conocimiento (KnowledgeSource)**.
- **1 Fuente de Capacidad (CapabilitySource)**.
- **N Servidores (BMC-S)**.

KnowledgeSource y CapabilitySource se relacionan con el Orquestador. El Orquestador mantiene la comunicación operativa con una o varias instancias BMC-S.

## Diagrama

```text
 K.S   C.S
    \ /
     |
 Orquestador <-> N Servidor(es)
```
