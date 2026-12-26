# Objetivo de compatibilidad

Este documento establece el objetivo normativo de compatibilidad multiplataforma de BMC. Se aplica tanto a las aplicaciones como a los servicios que forman parte de ellas.

## Matriz de plataformas objetivo

| Componente | Windows | GNU/Linux | macOS | Termux |
|---|:---:|:---:|:---:|:---:|
| BMC-S (cliente) | Sí | Sí | Sí | Sí |
| BMC-O (servidor/orquestador) | Sí | Sí | Sí | No |
| KnowledgeSource | Sí | Sí | Sí | No |
| CapabilitySource | Sí | Sí | Sí | No |

Windows, GNU/Linux y macOS son objetivos para todos los componentes. Termux es objetivo exclusivamente para BMC-S. GNU/Linux no queda restringido a Ubuntu. Termux se considera un entorno Android basado en Linux con particularidades propias; su inclusión no implica equivalencia de entorno con una distribución GNU/Linux de escritorio.

KnowledgeSource incluye el software BMC que implementa el acceso a PostgreSQL. La compatibilidad del cliente Psycopg y del código BMC debe probarse en cada plataforma objetivo; el servidor PostgreSQL puede desplegarse local o remotamente y su propia matriz de sistemas operativos no queda definida por esta tabla.

## Objetivo y estado verificado

La inclusión de una plataforma en la matriz establece un objetivo de ingeniería, no una afirmación de que el software ya funcione o haya sido validado allí.

- **Objetivo:** Windows, GNU/Linux y macOS para BMC-O, KnowledgeSource y CapabilitySource; Windows, GNU/Linux, macOS y Termux para BMC-S.
- **Estado verificado:** debe determinarse mediante ejecuciones de pruebas registradas por plataforma. No se debe inferir a partir de pruebas realizadas en otro sistema operativo.
- **Termux:** es objetivo exclusivamente para BMC-S. No dispone de un runner oficial hospedado por GitHub Actions en este proyecto; BMC-S se valida manualmente en un dispositivo/entorno Termux.

Una plataforma solo podrá declararse verificada cuando la suite correspondiente haya finalizado correctamente en un entorno representativo de esa plataforma. Para Windows, GNU/Linux y macOS, los resultados se obtendrán de los runners nativos de GitHub Actions. Para BMC-S en Termux, el resultado debe proceder de una ejecución manual real y acompañarse de la versión de Android/Termux, Python, dependencias y salida de las pruebas.

## Ejecución automatizada de pruebas

GitHub Actions ejecutará la suite de pruebas en runners hospedados de Windows, Ubuntu (GNU/Linux) y macOS ante cada `push` y `pull_request`. La matriz se ejecutará de forma independiente por sistema operativo para que un fallo no oculte los resultados de los demás. La dependencia T-Shell Core es privada: el repositorio BMC debe tener configurado el secreto `T_SHELL_CORE_DEPLOY_KEY` con una clave SSH de solo lectura autorizada en ese repositorio. Sin ese secreto, la instalación de dependencias en CI fallará.

Termux no se simulará mediante un runner Linux convencional: las diferencias de Android, Bionic, almacenamiento y entorno de paquetes requieren validación real de BMC-S en Termux. BMC-O, KnowledgeSource y CapabilitySource no tienen Termux como plataforma objetivo.

La automatización valida el código y las dependencias instalables en cada runner. No sustituye pruebas de integración que requieran servicios externos, credenciales, hardware o condiciones de despliegue específicas. Esas pruebas deben identificarse por separado.

## Validación manual de BMC-S en Termux

La validación de Termux se limita al cliente BMC-S. No se deben instalar ni ejecutar BMC-O, KnowledgeSource o CapabilitySource como parte de esta comprobación.

Desde la raíz del repositorio, en Termux:

```bash
pkg update
pkg install python git
python --version
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m py_compile bmc_s.py
python bmc_s.py --help
```

Para una prueba funcional, configurar BMC-S contra un BMC-O de pruebas autorizado y ejecutar una instancia con parámetros conservadores. Registrar junto con el resultado:

- Modelo/dispositivo y versión de Android.
- Versión de Termux.
- `python --version` y `python -m pip --version`.
- Commit probado (`git rev-parse HEAD`).
- Salida completa de instalación, compilación y ayuda.
- Resultado de la prueba funcional, errores y condiciones de red.

El conjunto de pruebas de BMC-S debe poder ejecutarse sin exigir privilegios root ni servicios externos no declarados. Las pruebas específicas de BMC-O, KnowledgeSource y CapabilitySource corresponden a Windows, GNU/Linux y macOS, no a Termux.

## Reglas de compatibilidad

- El código compartido no debe asumir rutas, separadores, permisos, señales, procesos, interfaces de red o comandos exclusivos de un sistema operativo.
- Las diferencias inevitables deben encapsularse detrás de adaptadores y documentarse.
- Las dependencias declaradas deben poder instalarse en las plataformas objetivo de cada componente o documentar claramente cualquier limitación real.
- Las pruebas deben evitar depender de estado global, rutas absolutas específicas de una máquina o servicios no declarados.
- Cuando una capacidad o dato no pueda soportarse u obtenerse en un entorno, debe indicarse explícitamente como no disponible o utilizar el valor `UNKNOWN` cuando corresponda al modelo de datos; no se deben inventar valores ni asumir capacidades.

Esta matriz es la referencia normativa del proyecto. Los módulos, recolectores, instrucciones de instalación, dependencias y pruebas deben respetarla sin ampliar ni reducir silenciosamente el alcance establecido.
