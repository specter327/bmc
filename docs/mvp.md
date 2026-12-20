# Producto Mínimo Viable (MVP)

## Propósito

El MVP tiene como finalidad demostrar, en un entorno propio y controlado, que BMC puede crear, distribuir, atender y completar tareas mediante la interacción entre BMC-O y una o más instancias BMC-S.

El MVP no representa todavía el despliegue público de BMC ni la incorporación de servidores de colaboradores. Es una etapa de validación previa a ese despliegue.

## Criterio de aceptación

BMC habrá alcanzado un **Producto Mínimo Viable** cuando se pueda completar satisfactoriamente el siguiente escenario:

1. Ejecutar **BMC-O** en el computador del usuario, con una distribución GNU/Linux (Linux Mint).
2. Ejecutar **BMC-S** en el celular del usuario mediante Termux, o alternativamente en el mismo computador desde un terminal independiente.
3. Crear una única tarea utilizando un único módulo soportado.
4. La tarea podrá consistir en una operación sencilla, por ejemplo, ordenar la ejecución de un `ping`.
5. Conseguir que BMC-S atienda la tarea, ejecute el módulo correspondiente y entregue el resultado a BMC-O.

El criterio se considera satisfecho cuando el flujo completo funciona de extremo a extremo: creación de la tarea, atención y ejecución por BMC-S y recepción del resultado en BMC-O.

## Entorno inicial de desarrollo y validación

Las primeras integraciones y pruebas se realizarán en dispositivos propios:

| Componente | Entorno inicial |
|---|---|
| BMC-O | Computador con GNU/Linux (Linux Mint) |
| BMC-S | Celular con Termux |
| BMC-S adicional | Proceso independiente en otro terminal del mismo computador |
| Conectividad | Red local o conexión USB tethering |
| Capacidades | Un módulo soportado para el criterio mínimo |

Las plataformas de interés inmediato para estas pruebas son GNU/Linux y Termux, porque son los entornos disponibles para el desarrollo y la validación inicial.

## Escalamiento posterior a la aceptación mínima

Una vez satisfecho el escenario mínimo, se aumentará el número de instancias BMC-S, simulando múltiples dispositivos, para demostrar la capacidad de BMC-O de orquestar la distribución y atención de tareas entre varias instancias.

Este escalamiento forma parte de la validación posterior del MVP básico; no modifica el criterio mínimo de aceptación descrito anteriormente.

## Preparación y despliegue posterior

Después de integrar las aplicaciones y demostrar su funcionamiento en el entorno propio, se preparará el despliegue en infraestructura pública:

1. Consolidar y documentar las aplicaciones BMC-O y BMC-S.
2. Preparar la configuración operativa de BMC-O para un dispositivo servidor.
3. Preparar BMC-O para su despliegue en un VPS con GNU/Linux, accesible a través de Internet.
4. Preparar BMC-S para operar desde dispositivos independientes conectados a través de Internet.
5. Validar la comunicación y el funcionamiento distribuido antes de incorporar servidores externos al entorno de operación.

El despliegue real se realizará después de completar las pruebas locales y contar con una versión suficientemente integrada y probada. En esa etapa, BMC-S podrá ejecutarse en dispositivos de colaboradores voluntarios que participen de forma expresa y autorizada, inicialmente en GNU/Linux y Termux.

El VPS público y los servidores voluntarios pertenecen a esta etapa posterior; no son requisitos para alcanzar el MVP local.

## Alcance y exclusiones del MVP

El objetivo es demostrar el flujo esencial de orquestación y ejecución distribuida. Para alcanzar este hito no se añadirán:

- Identidad.
- Estados adicionales.
- Firmas.
- Otras complejidades secundarias que no sean indispensables para completar el escenario de aceptación.

Estas exclusiones delimitan el alcance del MVP; no constituyen una decisión de descartar definitivamente dichas capacidades para etapas posteriores.
