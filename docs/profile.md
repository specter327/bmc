# Modelo de perfil y compatibilidad

## Matriz de compatibilidad

| Componente | Sistemas operativos |
|---|---|
| BMC-O | GNU/Linux: Ubuntu |
| BMC-S | Windows, GNU/Linux, macOS y Termux |

BMC-S tiene como plataformas actualmente operativas Termux y GNU/Linux. Windows y macOS forman parte de la compatibilidad prevista, pero no deben considerarse validados hasta ejecutar pruebas en esos entornos.

## Datos del perfil

- **Software:** sistema operativo, versión, distribución/plataforma y hostname.
- **Hardware:** RAM total en bytes, CPU y GPU.
- **Red:** interfaces y direcciones IPv4/IPv6 locales.

Cuando un dato no puede obtenerse de forma fiable, se representa explícitamente con la cadena `UNKNOWN`. No se deducen modelos de hardware, distribución ni interfaces. La GPU se mantiene en `UNKNOWN` porque no hay un proveedor multiplataforma implementado.

## Recolección local

`src/profile_collector.py` ofrece `collect_profile(role)`:

    python -m src.profile_collector --role BMC-S
    python -m src.profile_collector --role BMC-O

BMC-O rechaza la recolección si el entorno no es Ubuntu. BMC-S reconoce Windows, GNU/Linux, macOS y Termux. La detección de interfaces requiere `psutil`; si no está disponible, los campos correspondientes quedan como `UNKNOWN`.

La función realiza una recopilación local y no transmite datos ni contacta con BMC-O.

## Validación del modelo

Los métodos `from_dict` y `from_json` validan la estructura de los perfiles y entidades. Se rechazan tipos incorrectos, valores RAM negativos, interfaces mal formadas, roles no reconocidos y secciones requeridas ausentes. Los valores explícitamente desconocidos (`UNKNOWN`) se conservan.

Instalar la dependencia de UUIDv7 y ejecutar las pruebas unitarias desde la raíz del repositorio:

    python -m pip install -r requirements.txt
    python -m unittest discover -s tests -v

## Límites

La matriz declarada no equivale a validación empírica. Las plataformas Windows y macOS requieren pruebas de ejecución en sus respectivos sistemas antes de declararse verificadas. Las pruebas unitarias del modelo no sustituyen las pruebas del recolector en cada sistema operativo.
