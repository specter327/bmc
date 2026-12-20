# KnowledgeSource

## Responsabilidad

`KnowledgeSource` es la fuente persistente de conocimiento de BMC, implementada mediante PostgreSQL. Su responsabilidad comprende almacenar y proporcionar el conocimiento que BMC necesita conservar entre ejecuciones, tanto información de entidades como información operativa relacionada con la gestión de tareas.

La base de datos configurada constituye la fuente persistente autoritativa de los registros administrados por KnowledgeSource. La memoria de proceso de BMC-O puede mantener datos de trabajo, estructuras cargadas o cachés durante la ejecución, pero no debe considerarse almacenamiento duradero: su contenido temporal puede perderse cuando el proceso termina o se reinicia.

KnowledgeSource es conceptualmente distinta de `CapabilitySource`:

- **CapabilitySource** es el repositorio autoritativo de módulos, artefactos y sus contratos/capacidades. BMC-O lo administra y BMC-S lo consulta como usuario.
- **KnowledgeSource** conserva el conocimiento y los registros operativos que BMC necesita consultar y mantener a lo largo del tiempo.

## Dominio de conocimiento

KnowledgeSource deberá almacenar, como mínimo, las siguientes categorías de información:

### Perfiles de entidades

- Perfiles `Entity` entregados explícitamente por los componentes autorizados.
- Identificación lógica, rol y perfil asociado.
- Información necesaria para consultar los perfiles persistidos.

### Tareas

- Registros de tareas creadas por BMC-O.
- Definición de la tarea y referencia al módulo/capacidad requerido.
- Parámetros y datos asociados a la tarea.
- Información necesaria para conocer su situación dentro del ciclo operativo de BMC, incluidas las tareas pendientes y las finalizadas.
- Resultados y datos de finalización reportados o registrados.

### Campañas

- Registros y definición de campañas.
- Conjunto de tareas que componen cada campaña y sus relaciones.
- Parámetros y metadatos propios de la campaña.
- Información de progreso y resultados agregados que BMC-O necesite conservar.

### Auditoría

- Eventos explícitos de auditoría relacionados con las operaciones de BMC.
- Actor, acción, detalles y fecha de registro.

Estas categorías describen el alcance de conocimiento que deberá persistirse. No establecen por sí mismas estados adicionales, firmas, identidades ni mecanismos de verificación como requisitos del MVP. Los contratos y el modelo de datos concretos se definirán conforme evolucione el dominio de tareas y campañas.

## Relación con el almacenamiento en memoria de BMC-O

Actualmente, BMC-O mantiene en memoria la información operativa de tareas. Ese comportamiento es temporal y no constituye persistencia.

La evolución prevista es que BMC-O utilice KnowledgeSource para conservar las tareas, campañas y sus datos operativos. Después de esa integración:

- La información registrada en KnowledgeSource podrá recuperarse tras reiniciar BMC-O.
- La memoria de BMC-O podrá contener representaciones cargadas, cachés o datos de trabajo, sin sustituir el almacenamiento persistente.
- Las operaciones de creación y modificación de tareas y campañas deberán reflejarse en KnowledgeSource para que el registro duradero permanezca actualizado.
- BMC-O seguirá siendo responsable de la lógica de orquestación; KnowledgeSource será responsable de la persistencia y consulta del conocimiento.

La integración de KnowledgeSource con el flujo operativo de BMC-O todavía está pendiente. La existencia de la fuente y de su implementación actual no significa que las tareas y campañas ya estén persistidas.

## Estado de implementación

La implementación actual de `KnowledgeSource` proporciona:

- Persistencia de perfiles `Entity` que otro componente entregue explícitamente.
- Consulta de un perfil por su `logical_identification`.
- Registro explícito de eventos de auditoría.
- Conexión PostgreSQL mediante Psycopg 3 y configuración por variables de entorno.
- Creación de las tablas `bmc_entity_profiles` y `bmc_audit_events`.

**Todavía no implementa la persistencia de tareas, campañas, sus relaciones, parámetros, progreso ni resultados.** Tampoco está integrada en el flujo operativo de BMC-O/BMC-S. La ampliación del esquema y de la API de KnowledgeSource para cubrir ese dominio es trabajo pendiente.

## Configuración

KnowledgeSource se configura mediante los siguientes parámetros de conexión:

| Parámetro | Tipo / restricción | Descripción |
|---|---|---|
| `address` | IPv4, IPv6 o nombre DNS | Dirección del servidor de base de datos. |
| `port` | Entero entre 1 y 65535 | Puerto TCP del servicio de base de datos. |
| `username` | Cadena | Usuario de conexión. |
| `password` | Cadena | Contraseña del usuario de conexión. |
| `database` | Cadena; valor previsto: `bmc` | Nombre de la base de datos. |

El servidor de base de datos podrá desplegarse localmente, en el mismo dispositivo que BMC-O, o remotamente, en otro dispositivo accesible desde BMC-O. La ubicación local o remota no cambia el contrato de configuración: se indican la dirección y el puerto correspondientes.

En la práctica, KnowledgeSource utilizará **PostgreSQL**. El nombre de base de datos previsto es `bmc`.

La conexión usa PostgreSQL y el driver Psycopg 3. Los valores se leen mediante `KnowledgeSourceConfig.from_env()`:

| Variable | Descripción |
|---|---|
| `BMC_KNOWLEDGE_DB_HOST` | Dirección IP o hostname |
| `BMC_KNOWLEDGE_DB_PORT` | Puerto PostgreSQL |
| `BMC_KNOWLEDGE_DB_USER` | Usuario |
| `BMC_KNOWLEDGE_DB_NAME` | Base de datos |
| `BMC_KNOWLEDGE_DB_PASSWORD` | Contraseña |
| `BMC_KNOWLEDGE_DB_SSLMODE` | `verify-full` por defecto; también admite `verify-ca` |
| `BMC_KNOWLEDGE_DB_CONNECT_TIMEOUT` | Timeout en segundos; por defecto 10 |

La contraseña no debe escribirse en el repositorio, argumentos de línea de comandos ni logs. Debe inyectarse en el entorno desde un gestor de secretos o mecanismo equivalente. TLS está habilitado y la verificación del certificado no puede desactivarse desde esta configuración.

Ejemplo de entorno (sustituir los valores localmente):

```sh
export BMC_KNOWLEDGE_DB_HOST="db.example.internal"
export BMC_KNOWLEDGE_DB_PORT="5432"
export BMC_KNOWLEDGE_DB_USER="bmc_app"
export BMC_KNOWLEDGE_DB_NAME="bmc"
export BMC_KNOWLEDGE_DB_PASSWORD="obtener-desde-un-gestor-de-secretos"
```

## Esquema implementado actualmente

`initialize_schema()` crea, si no existen:

- `bmc_entity_profiles`: identidad, rol, perfil JSONB y fecha de actualización.
- `bmc_audit_events`: actor, acción, detalles JSONB y fecha de creación.

El esquema de tareas y campañas todavía debe diseñarse e incorporarse. No se deben asumir tablas, columnas, relaciones ni métodos de persistencia para esos datos hasta que se definan e implementen.

La inicialización requiere permisos DDL. En despliegues administrados, debe ejecutarse durante una etapa de preparación con credenciales separadas; la cuenta de ejecución no necesita conservar privilegios DDL. Para `bmc_audit_events`, la cuenta usada por la aplicación debe limitarse a `INSERT` y, si necesita consultar auditoría, `SELECT`. No debe recibir `UPDATE`, `DELETE` ni permisos para alterar o eliminar la tabla. Esta restricción debe imponerse en PostgreSQL: la API de Python por sí sola no garantiza inmutabilidad frente a otros clientes con privilegios.

## Uso implementado

```python
from src.knowledge_source import KnowledgeSource, KnowledgeSourceConfig

config = KnowledgeSourceConfig.from_env()
knowledge = KnowledgeSource(config)
knowledge.initialize_schema()

# Persistencia explícita: el llamador construye/obtiene la Entity.
knowledge.save_entity_profile(entity)
stored = knowledge.get_entity_profile(
    entity.identity.logical_identification
)
knowledge.record_audit_event(
    actor="operator",
    action="entity.profile.persisted",
    details={"entity_id": entity.identity.logical_identification},
)
```

Cada operación abre una conexión independiente. Las consultas usan parámetros SQL; los documentos se almacenan como JSONB. Los errores de conexión y persistencia se presentan como `KnowledgeSourceError`. La configuración oculta la contraseña en su representación (`repr`) para reducir el riesgo de exposición accidental en diagnósticos o logs.

## Separación de componentes

- **CapabilitySource:** mantiene el catálogo autoritativo de capacidades y contratos a partir de módulos Python instalados y cargados dinámicamente. No ejecuta directamente las operaciones de los módulos ni administra tareas.
- **KnowledgeSource:** proporciona persistencia duradera para perfiles, tareas, campañas, resultados y auditoría. El soporte implementado actualmente cubre perfiles y auditoría; las entidades del dominio de tareas y campañas están pendientes.
- **BMC-O:** conserva la responsabilidad de orquestar tareas y campañas. Actualmente mantiene los datos operativos de tareas en memoria; deberá integrar KnowledgeSource para persistirlos.
- **BMC-S:** participa en la atención y ejecución de tareas mediante los contratos de aplicación. No necesita conectarse a KnowledgeSource ni conocer su endpoint o credenciales. La persistencia central del conocimiento operativo corresponde a KnowledgeSource a través de BMC-O, no a un almacenamiento autónomo ni a una conexión directa desde BMC-S.

## Privacidad y operación

Los perfiles pueden contener hostname y direcciones IP locales. Los registros de tareas y campañas también pueden contener parámetros, resultados y metadatos operativos. Antes de persistir o permitir consultar esos datos, los componentes deben aplicar autorización, controles de acceso y políticas de retención correspondientes. Restringir el acceso de red al servidor PostgreSQL, usar una cuenta dedicada, limitar sus privilegios y proteger las copias de seguridad. Los eventos de auditoría no deben incluir contraseñas, tokens ni secretos.

## Acceso desde BMC-O y BMC-S

KnowledgeSource es una dependencia de persistencia del ecosistema gestionada a través de BMC-O. BMC-O es el único componente BMC que necesita conocer y conectarse a KnowledgeSource para consultar y persistir tareas, campañas, perfiles y auditoría.

BMC-S no necesita conocer la existencia técnica de KnowledgeSource ni disponer de su dirección, puerto o credenciales. BMC-S reporta la información operativa a BMC-O mediante el contrato de comunicación correspondiente; BMC-O es responsable de persistirla en KnowledgeSource. No se establece conectividad directa entre BMC-S y la base de datos.