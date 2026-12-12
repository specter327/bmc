# BMC

## Descripción

BMC es un proyecto de software modular con una arquitectura centralizada.

## Componentes

- **BMC-O (Orchestrator):** componente de orquestación.
- **BMC-S (Server):** componente servidor.
- **CapabilitySource:** catálogo autoritativo que descubre metadatos y contratos mediante análisis estático del código Python. Consulta [docs/capability-source.md](docs/capability-source.md).

## Objetivo de compatibilidad

La matriz de compatibilidad del proyecto está definida en [docs/compatibility.md](docs/compatibility.md).

- **BMC-O:** GNU/Linux, distribución Ubuntu.
- **BMC-S:** Windows, GNU/Linux, macOS y Termux.
- **Estado actual de BMC-S:** Termux y GNU/Linux.
