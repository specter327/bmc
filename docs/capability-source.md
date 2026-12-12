# CapabilitySource

## Responsabilidad

CapabilitySource mantiene el catálogo autoritativo de capacidades de BMC. El catálogo se construye mediante importación dinámica de módulos Python ubicados en el directorio configurado. No se utilizan manifiestos JSON ni archivos laterales de metadatos.

CapabilitySource descubre y valida contratos. No orquesta tareas ni ejecuta directamente las operaciones de los módulos.

## Contrato del módulo

Una clase se considera candidata cuando su jerarquía de herencia contiene `ModuleContract` y declara un atributo de clase `CAPABILITY`.

La declaración contiene:

- `module_identification`: identificador estático e invariable.
- `module_version`: entero positivo e incremental.
- `module_name` y `module_description`.
- `parameters`: esquema serializado DataValue.
- `results`: esquema serializado DataValue.

Ejemplo conceptual:

```python
from bmc.module_contract import ModuleContract

class ExampleModule(ModuleContract):
    CAPABILITY = {
        "module_identification": "module.example",
        "module_version": 1,
        "module_name": "Example",
        "module_description": "Example capability",
        "parameters": {
            # Representación completa de PrimitiveData o ComplexData.
        },
        "results": {
            # Representación completa de PrimitiveData o ComplexData.
        },
    }
```

La ruta de importación de `ModuleContract` del ejemplo es ilustrativa; cada módulo debe utilizar la ubicación real de la clase base definida por BMC.

## Integración con DataValue

CapabilitySource requiere `datavalue>=0.1.21,<0.2`.

Los campos `parameters` y `results` contienen las representaciones serializadas de `PrimitiveData` o `ComplexData`. CapabilitySource reconstruye los esquemas mediante `PrimitiveData.from_dict()` y `ComplexData.from_dict()`.

Se exige `data_class=True`: los contratos son plantillas reutilizables, no valores instanciados.

Cada `CapabilityModule` expone:

- `parameters_schema`: esquema DataValue reconstruido.
- `results_schema`: esquema DataValue reconstruido.
- `validate_parameters(value)`: validación de parámetros.
- `validate_results(value)`: validación de resultados.

Las propiedades de esquema reconstruyen una instancia nueva en cada acceso. Los metadatos conservados por el catálogo son inmutables. En esquemas raíz `ComplexData` de tipo diccionario se exige coincidencia exacta de claves; posteriormente DataValue valida tipos, restricciones y estructuras anidadas.

Las respuestas externas deben publicar la representación serializada de los esquemas, no instancias Python.

## Descubrimiento dinámico

1. CapabilitySource recorre los archivos Python del directorio configurado.
2. Cada archivo candidato se carga mediante `importlib`.
3. La importación ejecuta el código de nivel de módulo conforme al comportamiento normal de Python.
4. CapabilitySource inspecciona las clases expuestas por el módulo importado.
5. Identifica las clases derivadas de `ModuleContract` que declaran `CAPABILITY`.
6. Valida los metadatos y reconstruye los esquemas DataValue.
7. Incorpora al catálogo la versión numéricamente más alta de cada identificación.

Los módulos que no declaren clases candidatas se ignoran. Los errores de importación o de validación se reportan como `CapabilitySourceError`.

### Confianza y ejecución de código

La importación dinámica ejecuta código. Por tanto, el directorio configurado debe contener exclusivamente módulos de confianza, instalados y controlados por el despliegue de BMC. No debe tratarse como un mecanismo para importar código arbitrario proporcionado por clientes o agentes.

La importación dinámica no constituye un sandbox ni aísla efectos secundarios. Si se requiere ejecutar código no confiable, debe hacerse fuera del proceso de CapabilitySource, mediante un mecanismo de aislamiento diseñado para ello.

## Identidad y versiones

Para cada identificación, el catálogo expone únicamente la versión numérica más alta encontrada. No hay rangos ni retrocompatibilidad: la compatibilidad requiere igualdad exacta de identificación y versión.

La repetición de una misma combinación de identificación y versión es un error, incluso cuando existe otra versión superior.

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

- El descubrimiento importa módulos Python y ejecuta su código de nivel superior.
- CapabilitySource mantiene el catálogo y valida contratos; no ejecuta operaciones de módulos.
- No implementa cola, asignación, reclamación ni comunicación entre BMC-O y BMC-S.
