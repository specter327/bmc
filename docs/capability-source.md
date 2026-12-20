# CapabilitySource

## Responsabilidad

CapabilitySource es el repositorio autoritativo de módulos de un ecosistema BMC. Mantiene los artefactos de los módulos y el catálogo de sus capacidades, metadatos y contratos. Se ofrece como un servicio independiente con una API HTTP; puede desplegarse en el mismo dispositivo que BMC-O o en otro servidor.

El BMC-O de cada ecosistema conoce la dirección, el puerto y la credencial administrativa del CapabilitySource autoritativo. BMC-O tiene el rol `admin`; las instancias BMC-S acceden con el rol `user`. CapabilitySource autentica las solicitudes y aplica autorización según el rol. El mecanismo de provisión y control de acceso de BMC-S autorizados está pendiente de definición.

CapabilitySource administra el catálogo y distribuye artefactos solicitados por usuarios autorizados. No orquesta tareas ni ejecuta directamente las operaciones de los módulos.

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

## Configuración de conexión y acceso

CapabilitySource se configura mediante los siguientes parámetros:

| Parámetro | Tipo / restricción | Descripción |
|---|---|---|
| `address` | IPv4, IPv6 o nombre DNS | Dirección del servicio CapabilitySource. |
| `port` | Entero entre 1 y 65535 | Puerto HTTP del servicio. |
| `role` | `admin` o `user` | Rol con el que se autentica el consumidor. |
| `password` | Cadena; solo para `admin` | Credencial del administrador, utilizada por BMC-O. |

BMC-O se conecta con el rol `admin` y utiliza la contraseña administrativa para gestionar el repositorio y el catálogo. BMC-S accede con el rol `user`, limitado a las operaciones de consulta y descarga autorizadas.

**Pendiente de definición:** todavía no está establecido el mecanismo mediante el cual BMC-O controlará y habilitará el acceso de sus instancias BMC-S autorizadas a CapabilitySource. La arquitectura de identidad de BMC contempla UUIDv7 para identidad lógica y Ed25519 para identidad criptográfica; las firmas Ed25519 podrán respaldar tokens de autorización para el rol `user`. Quedan por definir la emisión, distribución, validación, vigencia y revocación de esos tokens, así como la distribución de claves públicas de confianza. No se presupone que BMC-S comparta la contraseña administrativa ni que el mecanismo de tokens esté implementado.

La dirección y el puerto identifican el servicio, independientemente de que se despliegue en el mismo dispositivo que BMC-O o en un servidor remoto.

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

CapabilitySource puede desplegarse:

1. En el mismo dispositivo servidor que BMC-O, como servicio independiente.
2. En un dispositivo servidor distinto, accesible desde BMC-O y BMC-S mediante la red.

En ambos casos existe una única fuente autoritativa configurada para cada ecosistema BMC. La configuración de BMC-O debe identificar explícitamente la dirección, el puerto, el rol `admin` y la contraseña administrativa de esa fuente. BMC-S utiliza el rol `user` para consultar, enumerar y descargar módulos. El procedimiento por el que BMC-O autoriza y habilita a sus BMC-S para obtener acceso queda pendiente de definición.

El servicio puede compartir infraestructura física con BMC-O, pero conserva su propio límite funcional, API, autenticación y ciclo de vida. La co-ubicación no significa que CapabilitySource forme parte del proceso de BMC-O.

## Implementación actual y objetivo arquitectónico

La implementación local existente en `src/capability_source.py` descubre paquetes Python mediante `importlib` desde un directorio configurado. El `__init__.py` de cada paquete es la interfaz pública del módulo y expone la clase que cumple `ModuleContract` y declara `CAPABILITY`; CapabilitySource valida sus esquemas DataValue. Este mecanismo es el cargador local de capacidades; todavía no implementa el servicio HTTP remoto, el repositorio de artefactos, las credenciales/roles ni las operaciones administrativas y de usuario descritas en este documento.

La evolución deberá conservar el contrato ModuleContract y la validación DataValue, integrando el cargador local con el servicio de repositorio. La importación dinámica ejecuta código: los artefactos descargados deben tratarse como software instalado explícitamente y de confianza, no como código que deba ejecutarse automáticamente por el mero hecho de consultarlo o descargarlo.