# CapabilitySource

## Responsabilidad

CapabilitySource es el componente que mantiene el catálogo autoritativo de capacidades de BMC. En esta etapa, el repositorio de manifiestos permanece dentro del repositorio monolítico de BMC. Su separación a un repositorio GitHub independiente queda como posibilidad futura.

El componente publica metadatos de módulos y sus contratos. No orquesta tareas ni ejecuta operaciones.

## Identidad y versiones

Cada módulo declara:

- module_identification: identificador estático e invariable.
- module_version: entero positivo e incremental.
- module_name y module_description.
- parameters: descripción declarativa de los parámetros.
- results: descripción declarativa de los resultados.

Para cada identificación, el catálogo expone únicamente la versión numérica más alta disponible. No hay rangos ni retrocompatibilidad: la compatibilidad requiere igualdad exacta de identificación y versión. Dos manifiestos con la misma identificación y versión constituyen un error.

El catálogo es autoritativo. Un consumidor no puede modificarlo ni degradarlo a partir de información local.

## Formato y ubicación

Los manifiestos son archivos JSON llamados module.json, ubicados en subdirectorios del directorio indicado al construir CapabilitySource.

Ejemplo estructural:

~~~json
{
  "module_identification": "module.example",
  "module_version": 1,
  "module_name": "Example",
  "module_description": "Example capability contract",
  "parameters": {
    "type": "object",
    "properties": {}
  },
  "results": {
    "type": "object",
    "properties": {}
  }
}
~~~

Las secciones parameters y results son descripciones declarativas. La integración de validadores DataValue debe consumir estas especificaciones; este componente no presupone ni ejecuta código de módulo.

## Uso

~~~python
from src.capability_source import CapabilitySource

source = CapabilitySource("capabilities")
modules = source.load()

# Consulta descriptiva
module = source.get("module.example")

# Compatibilidad estricta
compatible = source.is_compatible("module.example", 1)
~~~

## Límites de esta integración

- La carga procesa únicamente manifiestos JSON; no importa ni ejecuta archivos Python.
- No implementa cola, asignación, reclamación ni ejecución de tareas.
- No implementa comunicación entre BMC-O y BMC-S.
- No incorpora una operación HTTP GET ni otro módulo ejecutable.
- La especificación declarativa queda preparada para integrarse con DataValue, pero no se añade aquí una dependencia ni un adaptador que no esté presente en el repositorio.

Esta separación permite inspeccionar y comparar capacidades sin ejecutar código procedente del repositorio de módulos.
