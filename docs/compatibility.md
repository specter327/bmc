# Objetivo de compatibilidad

Este documento establece el objetivo normativo de compatibilidad multiplataforma de BMC. Se aplica tanto a las aplicaciones como a los servicios que forman parte de ellas.

## Matriz de plataformas objetivo

| Componente | Windows | GNU/Linux | macOS |
|---|:---:|:---:|:---:|
| BMC-S (cliente) | Sí | Sí | Sí |
| BMC-O (servidor/orquestador) | Sí | Sí | Sí |
| KnowledgeSource | Sí | Sí | Sí |
| CapabilitySource | Sí | Sí | Sí |

Los tres sistemas operativos son objetivos de compatibilidad equivalentes para todos los componentes enumerados. GNU/Linux no queda restringido a Ubuntu.

KnowledgeSource incluye el software BMC que implementa el acceso a PostgreSQL. La compatibilidad del cliente Psycopg y del código BMC debe probarse en los tres sistemas; el servidor PostgreSQL puede desplegarse local o remotamente y su propia matriz de sistemas operativos no queda definida por esta tabla.

## Objetivo y estado verificado

La inclusión de una plataforma en la matriz establece un objetivo de ingeniería, no una afirmación de que el software ya funcione o haya sido validado allí.

- **Objetivo:** Windows, GNU/Linux y macOS para BMC-S, BMC-O, KnowledgeSource y CapabilitySource.
- **Estado verificado:** debe determinarse mediante ejecuciones de pruebas registradas por plataforma. No se debe inferir a partir de pruebas realizadas en otro sistema operativo.
- **Termux:** deja de formar parte de la matriz normativa de plataformas objetivo. Su funcionamiento previo o experimental no constituye garantía de compatibilidad futura.

Una plataforma solo podrá declararse verificada cuando la suite correspondiente haya finalizado correctamente en un runner o entorno nativo de ese sistema operativo. Los resultados deben poder consultarse en GitHub Actions.

## Ejecución automatizada de pruebas

GitHub Actions ejecutará la suite de pruebas en runners hospedados de Windows, Ubuntu (GNU/Linux) y macOS ante cada `push` y `pull_request`. La matriz se ejecutará de forma independiente por sistema operativo para que un fallo no oculte los resultados de los demás.

La automatización valida el código y las dependencias instalables en cada runner. No sustituye pruebas de integración que requieran servicios externos, credenciales, hardware o condiciones de despliegue específicas. Esas pruebas deben identificarse por separado.

## Reglas de compatibilidad

- El código compartido no debe asumir rutas, separadores, permisos, señales, procesos, interfaces de red o comandos exclusivos de un sistema operativo.
- Las diferencias inevitables deben encapsularse detrás de adaptadores y documentarse.
- Las dependencias declaradas deben poder instalarse en las tres plataformas objetivo.
- Las pruebas deben evitar depender de estado global, rutas absolutas específicas de una máquina o servicios no declarados.
- Cuando una capacidad o dato no pueda soportarse u obtenerse en un entorno, debe indicarse explícitamente como no disponible o utilizar el valor `UNKNOWN` cuando corresponda al modelo de datos; no se deben inventar valores ni asumir capacidades.

Esta matriz es la referencia normativa del proyecto. Los módulos, recolectores, instrucciones de instalación, dependencias y pruebas deben respetarla sin ampliar ni reducir silenciosamente el alcance establecido.
