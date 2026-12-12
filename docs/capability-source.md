# CapabilitySource

## Responsabilidad

CapabilitySource mantiene el catálogo autoritativo de capacidades de BMC. El catálogo se construye mediante descubrimiento estático de código Python dentro del directorio indicado. No se utilizan manifiestos JSON ni archivos laterales de metadatos.

El componente publica metadatos y contratos de módulos. No orquesta tareas ni ejecuta operaciones.

## Contrato de descubrimiento

Una clase se considera candidata cuando hereda de `ModuleContract` y declara un atributo de clase `CAPABILITY` compuesto exclusivamente por literales Python.

La declaración `CAPABILITY` contiene:

- `module_identification`: identificador estático e invariable.
- `module_version`: entero positivo e incremental.
- `module_name` y `module_description`.
- `parameters`: esquema serializado de DataValue.
- `results`: esquema serializado de DataValue.

Los esquemas son diccionarios literales con la representación nativa de `PrimitiveData.to_dict()` o `ComplexData.to_dict()`. No se construyen instancias DataValue durante el análisis AST.

Ejemplo conceptual de una declaración de módulo:

```python
class ExampleModule(ModuleContract):
    CAPABILITY = {
        "module_identification": "module.example",
        "module_version": 1,
        "module_name": "Example",
        "module_description": "Example capability",
        "parameters": {
            "DATA_TYPE": "dict",
            "NAME": "Parameters",
            "DESCRIPTION": None,
            "VALUE": None,
            "MAXIMUM_LENGTH": None,
            "MINIMUM_LENGTH": None,
            "POSSIBLE_VALUES": {
                "name": {
                    "__type__": "PrimitiveData",
                    "content": {
                        "DATA_TYPE": "str",
                        "VALUE": None,
                        "NAME": "Name",
                        "DESCRIPTION": None,
                        "MAXIMUM_LENGTH": None,
                        "MINIMUM_LENGTH": 1,
                        "MAXIMUM_SIZE": None,
                        "MINIMUM_SIZE": None,
                        "POSSIBLE_VALUES": None,
                        "REGULAR_EXPRESSION": None,
                        "DATA_CLASS": True,
                        "__type__": "PrimitiveData",
                    },
                },
            },
            "DATA_CLASS": True,
            "VALIDATION_MODE": "any",
            "__type__": "ComplexData",
        },
        "results": {
            "DATA_TYPE": "bool",
            "VALUE": None,
            "NAME": "Success",
            "DESCRIPTION": None,
            "MAXIMUM_LENGTH": None,
            "MINIMUM_LENGTH": None,
            "MAXIMUM_SIZE": None,
            "MINIMUM_SIZE": None,
            "POSSIBLE_VALUES": None,
            "REGULAR_EXPRESSION": None,
            "DATA_CLASS": True,
            "__type__": "PrimitiveData",
        },
    }
```

El ejemplo muestra un esquema compuesto para parámetros y un esquema primitivo para resultados. Ambos son representaciones literales válidas para reconstrucción mediante DataValue.

## Integración con DataValue

CapabilitySource depende de `datavalue>=0.1.21,<0.2`.

Durante el descubrimiento:

1. Python source se analiza mediante `ast`.
2. Se extraen exclusivamente literales con `ast.literal_eval`.
3. Los esquemas serializados se reconstruyen mediante `PrimitiveData.from_dict()` o `ComplexData.from_dict()`.
4. Se exige `data_class=True`, porque el contrato debe ser una plantilla reutilizable y no un valor ya instanciado.
5. Se rechazan tipos de esquema desconocidos o esquemas que DataValue no pueda reconstruir de forma segura.

La reconstrucción usa el mapeo controlado de tipos que implementa DataValue; no se importan clases arbitrarias declaradas en el código inspeccionado.

Cada `CapabilityModule` expone:

- `parameters_schema`: instancia DataValue reconstruida para parámetros.
- `results_schema`: instancia DataValue reconstruida para resultados.
- `validate_parameters(value)`: valida parámetros con DataValue.
- `validate_results(value)`: valida resultados con DataValue.

Las propiedades de esquema reconstruyen una instancia nueva en cada acceso. Así, un consumidor no puede mutar accidentalmente el contrato conservado por el catálogo.

Cuando el esquema raíz es un `ComplexData` de tipo `dict` con reglas de mapeo, CapabilitySource exige que las claves recibidas coincidan exactamente con las declaradas: no se admiten claves ausentes ni adicionales. Después, DataValue valida tipos, restricciones y estructuras anidadas.

Los esquemas se publican en su representación serializada mediante `to_dict()`; no se exponen instancias Python en las respuestas de API.

## Proceso de descubrimiento

1. CapabilitySource recorre los archivos `.py` del directorio configurado.
2. Analiza el código fuente mediante `ast`.
3. Identifica clases que heredan de `ModuleContract`.
4. Extrae el atributo literal `CAPABILITY`.
5. Reconstruye y verifica los esquemas DataValue.
6. Construye el catálogo en memoria.

**No importa módulos, no instancia clases de módulo y no ejecuta código encontrado en los archivos.** Las declaraciones que utilicen llamadas a funciones, expresiones ejecutables u otros valores no literales son rechazadas.

Las clases que heredan de `ModuleContract` pero no declaran `CAPABILITY` se ignoran. Las clases ajenas a `ModuleContract` también se ignoran.

## Identidad y versiones

Para cada identificación, el catálogo expone únicamente la versión numérica más alta encontrada. No hay rangos ni retrocompatibilidad: la compatibilidad requiere igualdad exacta de identificación y versión.

La repetición de una misma combinación de identificación y versión es un error, incluso cuando existe otra versión superior.

El catálogo es autoritativo. Los metadatos se conservan como estructuras inmutables y las exportaciones se entregan como copias.

## Uso

```python
from src.capability_source import CapabilitySource

source = CapabilitySource("src/modules")
modules = source.load()

module = source.get("module.example")
parameters_valid = module.validate_parameters({"name": "node-a"})
results_valid = module.validate_results({"ok": True})
```

## Límites

- El descubrimiento es estático; no importa ni ejecuta módulos.
- DataValue valida contratos declarativos, no implementaciones de ejecución.
- No implementa cola, asignación, reclamación ni ejecución de tareas.
- No implementa comunicación entre BMC-O y BMC-S.
