# CapabilitySource

## Responsabilidad

CapabilitySource es el repositorio autoritativo de módulos del ecosistema BMC. Mantiene los artefactos, el catálogo de capacidades, metadatos y contratos de módulos. Durante el MVP se administra localmente desde BMC-O y forma parte de su composición como `CapabilitySourceService`; no es un proceso, servidor ni dispositivo independiente.

CapabilitySource conserva un límite funcional propio y expone su API mediante un router que se monta en el ASGIServer común de BMC-O. El servidor HTTP/ASGI pertenece a la aplicación BMC-O y aloja las rutas de sus servicios; CapabilitySource no crea ni administra un servidor HTTP separado.

BMC-O administra el repositorio y el catálogo. BMC-S consume las operaciones que se habiliten para servidores. La separación entre operaciones administrativas y de consulta/descarga se conserva como límite de autorización; el mecanismo concreto de autenticación y autorización para esas operaciones permanece sujeto a su definición e implementación.

CapabilitySource administra el catálogo y distribuye artefactos solicitados por consumidores autorizados. No orquesta tareas ni ejecuta directamente las operaciones de los módulos.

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

1. CapabilitySource recorre recursivamente el repositorio configurado y localiza interfaces de paquete `__init__.py` y archivos Python auxiliares.
2. Cada directorio de módulo se carga como paquete bajo un espacio de nombres privado asociado a la ruta del repositorio.
3. El `__init__.py` de cada paquete de módulo es su interfaz pública y se importa mediante `importlib`; los archivos auxiliares pueden ser importados por esa interfaz.
4. Los imports relativos dentro de los paquetes del repositorio se resuelven dentro de ese espacio de nombres.
5. CapabilitySource inspecciona las clases definidas por cada interfaz o archivo candidato, no las clases que este importa.
6. Identifica las subclases de la clase base canónica `ModuleContract` que declaran `CAPABILITY`.
7. Valida los metadatos y reconstruye los esquemas DataValue.
8. Incorpora al catálogo la versión numéricamente más alta de cada identificación.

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

## Organización del repositorio

El repositorio contiene una colección de módulos que cumplen el contrato canónico ModuleContract:

```text
modules/
  module_x/
    __init__.py  # Interfaz pública y declaración ModuleContract/CAPABILITY
    ...
  module_y/
    __init__.py
    ...
```

Cada módulo publicado es un paquete Python. Su `__init__.py` constituye la interfaz de entrada y expone la implementación que hereda de `ModuleContract`; la clase de implementación declara `CAPABILITY` y sus esquemas DataValue de parámetros y resultados. La implementación debe proporcionar `execute`, `verify_parameters` y `verify_results`; CapabilitySource no registra clases que permanezcan abstractas por incumplir esos métodos. Los demás archivos del directorio contienen la implementación auxiliar que necesite el paquete. El artefacto descargable contiene el paquete completo; el catálogo expone la información necesaria para descubrirlo y comprobar su contrato.

## Configuración y autorización

CapabilitySource es local a la instalación de BMC-O durante el MVP. Por ello, BMC-O no necesita una dirección de red, un puerto ni una credencial de conexión para localizar un servicio CapabilitySource remoto: la integración se realiza mediante la composición de servicios y el contrato interno de BMC-O.

Las operaciones se separan conceptualmente por autoridad:

| Consumidor | Operaciones previstas |
|---|---|
| BMC-O (`admin`) | Añadir, actualizar, eliminar, habilitar y deshabilitar módulos; administrar el catálogo. |
| BMC-S (`user`) | Consultar módulos y contratos, y descargar módulos habilitados cuando la API de BMC-O lo autorice. |

Los nombres `admin` y `user` describen los permisos funcionales previstos; no establecen por sí mismos un mecanismo de autenticación ya implementado. La emisión, distribución, validación, vigencia y revocación de credenciales o tokens para BMC-S siguen pendientes. No se presupone que BMC-S comparta credenciales administrativas.

El puerto y la dirección de red corresponden al ASGIServer de BMC-O, que aloja los routers de los servicios. CapabilitySource no tiene un endpoint de red ni un puerto independiente en el MVP.

## API y operaciones

La API de CapabilitySource puede implementarse mediante HTTP. La API separa las operaciones administrativas de las operaciones disponibles para usuarios.

### Administrador

El rol administrador corresponde a BMC-O y permite:

- **Añadir módulo:** incorporar un módulo nuevo al repositorio.
- **Eliminar módulo:** retirar un módulo del repositorio y del catálogo disponible.
- **Actualizar módulo:** publicar una nueva versión del módulo existente.
- **Habilitar módulo:** permitir que el módulo vuelva a estar disponible para consulta y descarga.
- **Deshabilitar módulo:** impedir nuevas consultas/descargas del módulo sin confundir esta operación con su eliminación.

### Usuario

El rol usuario corresponde a BMC-S y permite:

- **Descargar módulo:** obtener el artefacto de un módulo disponible.
- **Consultar módulos:** enumerar los módulos disponibles en el catálogo.
- **Consultar módulo:** consultar directamente los metadatos y el contrato de un módulo.

Las operaciones de administración no están disponibles para el rol usuario. Las credenciales y los permisos se validan en CapabilitySource; no basta con ocultar operaciones en la interfaz cliente.

## Versionado y disponibilidad

- La identificación del módulo es estable e invariable.
- La versión es numérica, positiva e incremental.
- No pueden coexistir varias versiones publicadas de una misma identificación de módulo.
- Al actualizar un módulo, la versión nueva debe ser superior a la versión vigente y pasa a ser la única versión disponible para esa identificación.
- No hay rangos de compatibilidad ni retrocompatibilidad implícita: la compatibilidad requiere igualdad exacta de identificación y versión.
- Un módulo deshabilitado permanece registrado, pero no está disponible para nuevas consultas operativas ni descargas.
- Eliminar un módulo lo retira del repositorio/catálogo disponible; no equivale a deshabilitarlo.

## Despliegue y autoridad

En el MVP existe una instancia autoritativa de CapabilitySource por ecosistema y su repositorio reside localmente en la instalación de BMC-O. `CapabilitySourceService` administra ese repositorio dentro de la composición de BMC-O y expone sus operaciones mediante un router montado en el ASGIServer de BMC-O.

CapabilitySource no tiene un ciclo de vida de proceso independiente ni requiere instalación en otro dispositivo. Su ciclo de vida como servicio queda subordinado al ciclo de vida de la aplicación BMC-O: se compone, inicializa y detiene junto con los demás servicios de la aplicación.

La separación de CapabilitySource hacia un servicio compartido o una instalación independiente podrá evaluarse en una arquitectura futura, por ejemplo, si varias instancias BMC-O necesitan consumir un catálogo común. Esa posibilidad no forma parte del MVP ni altera la ubicación local definida para esta etapa.

## Implementación actual y objetivo arquitectónico

La implementación existente en `src/capability_source.py` descubre paquetes Python mediante `importlib` desde un directorio configurado. El `__init__.py` de cada paquete es la interfaz pública del módulo y expone la clase que cumple `ModuleContract` y declara `CAPABILITY`; CapabilitySource valida sus esquemas DataValue. Este cargador local constituye la base técnica del repositorio de capacidades.

La arquitectura objetivo integra el cargador y la administración del repositorio en `CapabilitySourceService`, dentro de BMC-O, y expone sus operaciones a través del router de servicio montado en el ASGIServer de BMC-O. La API de servicio, la administración completa de artefactos y los mecanismos de autorización descritos en este documento no deben considerarse implementados solo por estar especificados.

La importación dinámica ejecuta código: los módulos deben proceder de fuentes de confianza y ser incorporados explícitamente al repositorio administrado. La consulta o descarga de un artefacto no debe provocar por sí sola su ejecución. El directorio de módulos no es un sandbox y no debe aceptar código arbitrario de clientes o agentes.

## Compatibilidad multiplataforma

CapabilitySource tiene como objetivos Windows, GNU/Linux y macOS. Termux es objetivo exclusivamente de BMC-S. La validación manual de Termux aplica únicamente a BMC-S; consulta [compatibility.md](compatibility.md). Esto incluye el descubrimiento dinámico mediante `importlib`, la resolución de paquetes y rutas del repositorio, y la integración de su servicio/API en BMC-O. La matriz normativa y el estado de verificación por sistema operativo se mantienen en [compatibility.md](compatibility.md).
