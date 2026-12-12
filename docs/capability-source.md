# CapabilitySource

## Responsabilidad

CapabilitySource mantiene el catálogo autoritativo de capacidades de BMC. El catálogo se construye mediante descubrimiento estático de código Python dentro del directorio indicado. No se utilizan manifiestos JSON ni archivos laterales de metadatos.

El componente publica metadatos y contratos de módulos. No orquesta tareas ni ejecuta operaciones.

## Contrato de descubrimiento

Una clase se considera candidata cuando hereda de `ModuleContract` y declara un atributo de clase `CAPABILITY` compuesto exclusivamente por literales Python.

Ejemplo:

```python
class ExampleModule(ModuleContract):
    CAPABILITY = {
        "module_identification": "module.example",
        "module_version": 1,
        "module_name": "Example",
        "module_description": "Example capability",
        "parameters": {
            "type": "object",
            "properties": {
                "value": {"type": "string"}
            }
        },
        "results": {
            "type": "object",
            "properties": {
                "ok": {"type": "boolean"}
            }
        },
    }
```

Las claves obligatorias son:

- `module_identification`: identificador estático e invariable.
- `module_version`: entero positivo e incremental.
- `module_name` y `module_description`.
- `parameters`: diccionario que describe los parámetros.
- `results`: diccionario que describe los resultados.

Las secciones `parameters` y `results` son datos declarativos escritos directamente en el código del módulo. Su integración con DataValue queda pendiente.

## Proceso de descubrimiento

1. CapabilitySource recorre los archivos `.py` del directorio configurado.
2. Analiza el código fuente mediante el módulo estándar `ast`.
3. Identifica clases que heredan de `ModuleContract`.
4. Extrae el atributo literal `CAPABILITY` mediante `ast.literal_eval`.
5. Valida los metadatos y construye el catálogo en memoria.

**No importa módulos, no instancia clases y no ejecuta código encontrado en los archivos.** Las declaraciones que utilicen llamadas a funciones, expresiones ejecutables u otros valores no literales son rechazadas.

Las clases que heredan de `ModuleContract` pero no declaran `CAPABILITY` se ignoran. Las clases ajenas a `ModuleContract` también se ignoran.

## Identidad y versiones

Para cada identificación, el catálogo expone únicamente la versión numérica más alta encontrada. No hay rangos ni retrocompatibilidad: la compatibilidad requiere igualdad exacta de identificación y versión.

La repetición de una misma combinación de identificación y versión es un error, incluso cuando existe otra versión superior.

El catálogo es autoritativo. Los consumidores no pueden modificar sus contratos publicados; los metadatos se exponen como estructuras inmutables y las exportaciones se entregan como copias.

## Uso

```python
from src.capability_source import CapabilitySource

source = CapabilitySource("src/modules")
modules = source.load()

module = source.get("module.example")
compatible = source.is_compatible("module.example", 1)
```

## Límites

- El descubrimiento es estático y metadata-only; no importa ni ejecuta módulos.
- No implementa cola, asignación, reclamación ni ejecución de tareas.
- No implementa comunicación entre BMC-O y BMC-S.
- No integra todavía DataValue.
