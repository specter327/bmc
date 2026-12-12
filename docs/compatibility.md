# Objetivo de compatibilidad

Este documento establece el objetivo de compatibilidad de los componentes BMC. La matriz es una directriz del proyecto y debe mantenerse como referencia para el diseño, la implementación, la documentación y las pruebas.

## BMC-O

Soportará compatibilidad para:

- GNU/Linux, exclusivamente en la distribución Ubuntu.

## BMC-S

Soportará compatibilidad multiplataforma:

- Windows
- GNU/Linux
- macOS
- Termux

> **Estado actual:** las plataformas actualmente operativas son Termux y GNU/Linux.

## Interpretación del estado

La lista de plataformas objetivo de BMC-S define el alcance de compatibilidad que debe alcanzarse; no implica que todas las plataformas estén ya implementadas o verificadas.

- **Actualmente operativas:** Termux y GNU/Linux.
- **Objetivo de compatibilidad:** Windows y macOS, además de las plataformas actualmente operativas.
- **BMC-O:** Ubuntu sobre GNU/Linux.

No se debe declarar una plataforma como verificada sin pruebas realizadas en esa plataforma. Cuando una capacidad o dato no pueda soportarse u obtenerse en un entorno, debe indicarse explícitamente como no disponible o utilizar el valor `UNKNOWN` cuando corresponda al modelo de datos; no se deben inventar valores ni asumir capacidades.

## Referencia normativa

Esta matriz es el objetivo de compatibilidad del proyecto. Los módulos, recolectores, dependencias, instrucciones de instalación y pruebas deben documentar cualquier limitación respecto a ella, sin ampliar ni reducir silenciosamente el alcance establecido.
