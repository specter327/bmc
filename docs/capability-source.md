# CapabilitySource

## Responsabilidad

CapabilitySource mantiene el catálogo autoritativo de capacidades de BMC. El catálogo se construye mediante importación dinámica de módulos Python ubicados en el directorio configurado. No se utilizan manifiestos JSON ni archivos laterales de metadatos.

CapabilitySource descubre y valida contratos. No orquesta tareas ni ejecuta directamente las operaciones de los módulos.

## Contrato del módulo

BMC define una clase base canónica en `src/module_contract.py`:

```python
from src.module_contract import ModuleContract
```

Una clase candidata debe cumplir simultáneamente estas condiciones:

- Ser una subclase de esa clase base canónica (identidad de clase, no coincidencia de nombre).
- Declarar `CAPABILITY` directamente en su propio cuerpo de clase.
- Estar definida en el archivo Python que CapabilitySource está inspeccionando.

Las clases importadas desde otros archivos no se vuelven a registrar desde el archivo consumidor. Un mismo archivo puede declarar varias clases candidatas, cada una con su propia identificación y versión.

La declaración contiene:

- `module_identification`: identificador estático e invariable.
- `module_version`: entero positivo e incremental.
- `module_name` y `module_description`.
- `parameters`: esquema serializado DataValue.
- `results`: esquema serializado DataValue.

Ejemplo conceptual:

```python
from src.module_contract import ModuleContract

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

1. CapabilitySource recorre recursivamente los archivos `.py` del directorio configurado, excluyendo `__pycache__` y los archivos `__init__.py` como candidatos directos.
2. Los directorios se cargan como paquetes bajo un espacio de nombres privado asociado a la ruta del repositorio.
3. Si el directorio raíz o un subdirectorio contiene `__init__.py`, su inicializador se ejecuta como parte de la importación del paquete.
4. Cada archivo candidato se carga mediante `importlib`.
5. Los imports relativos dentro de los paquetes del repositorio se resuelven dentro de ese espacio de nombres.
6. CapabilitySource inspecciona únicamente las clases definidas por el archivo cargado, no las clases que este importa.
7. Identifica las subclases de la clase base canónica `ModuleContract` que declaran `CAPABILITY`.
8. Valida los metadatos y reconstruye los esquemas DataValue.
9. Incorpora al catálogo la versión numéricamente más alta de cada identificación.

Los módulos importados correctamente se conservan en `sys.modules` y se reutilizan en llamadas posteriores a `load()`; no se vuelven a ejecutar sus efectos de importación en cada carga. Los cambios en el código de los módulos requieren reiniciar el proceso para que se importen las nuevas versiones. Si una carga falla, CapabilitySource retira de `sys.modules` los paquetes y módulos que esa carga alcanzó a incorporar.

Los módulos que no declaren clases candidatas se ignoran. Los errores de importación o de validación se reportan como `CapabilitySourceError`.

### Confianza y ejecución de código

La importación dinámica ejecuta código. Por tanto, el directorio configurado debe contener exclusivamente módulos de confianza, instalados y controlados por el despliegue de BMC. No debe tratarse como un mecanismo para importar código arbitrario proporcionado por clientes o agentes.

La importación dinámica no constituye un sandbox ni aísla efectos secundarios. Los inicializadores de paquetes también pueden ejecutarse. Si se requiere ejecutar código no confiable, debe hacerse fuera del proceso de CapabilitySource, mediante un mecanismo de aislamiento diseñado para ello.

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
