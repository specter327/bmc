# KnowledgeSource

## Responsabilidad

`KnowledgeSource` es el adaptador de persistencia PostgreSQL de BMC. La base de datos configurada es la fuente autoritativa de los registros que este componente almacena. El componente no reemplaza a `CapabilitySource`: este último descubre capacidades y contratos mediante importación dinámica de módulos Python.

La implementación actual se limita a:

- Persistir perfiles `Entity` que otro componente entregue explícitamente.
- Consultar un perfil por su `logical_identification`.
- Añadir eventos explícitos de auditoría.

No descubre dispositivos, no recolecta ni transmite perfiles, no recibe telemetría de forma autónoma y no implementa colas, campañas, asignaciones, reclamaciones, estados ni resultados de tareas. No establece comunicación con BMC-S.

## Configuración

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

## Esquema

`initialize_schema()` crea, si no existen:

- `bmc_entity_profiles`: identidad, rol, perfil JSONB y fecha de actualización.
- `bmc_audit_events`: actor, acción, detalles JSONB y fecha de creación.

La inicialización requiere permisos DDL. En despliegues administrados, debe ejecutarse durante una etapa de preparación con credenciales separadas; la cuenta de ejecución no necesita conservar privilegios DDL. Para `bmc_audit_events`, la cuenta usada por la aplicación debe limitarse a `INSERT` y, si necesita consultar auditoría, `SELECT`. No debe recibir `UPDATE`, `DELETE` ni permisos para alterar o eliminar la tabla. Esta restricción debe imponerse en PostgreSQL: la API de Python por sí sola no garantiza inmutabilidad frente a otros clientes con privilegios.

## Uso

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
- **KnowledgeSource:** almacena exclusivamente los perfiles y eventos que le entrega explícitamente el código llamador.
- **BMC-O / BMC-S:** su integración con estas fuentes debe realizarse mediante los servicios y contratos propios de cada aplicación; la existencia de las fuentes no implica que ya estén conectadas al flujo operativo.

## Privacidad y operación

Los perfiles pueden contener hostname y direcciones IP locales. Antes de persistirlos, el llamador debe contar con autorización y aplicar las políticas de retención y acceso correspondientes. Restringir el acceso de red al servidor PostgreSQL, usar una cuenta dedicada, limitar sus privilegios y proteger las copias de seguridad. Los eventos de auditoría no deben incluir contraseñas, tokens ni secretos.
