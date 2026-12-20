# Producto Mínimo Viable (MVP)

## Criterio de aceptación

BMC habrá alcanzado un **Producto Mínimo Viable** cuando se pueda completar satisfactoriamente el siguiente escenario:

1. Ejecutar **BMC-O** en el computador del usuario, con una distribución GNU/Linux (Linux Mint).
2. Ejecutar **BMC-S** en el celular del usuario mediante Termux, o alternativamente en el mismo computador desde un terminal independiente.
3. Crear una única tarea que utilice un único módulo soportado.
4. Utilizar una operación sencilla y verificable como tarea inicial, por ejemplo, ejecutar un `ping`.
5. Conseguir que BMC-S reclame y atienda la tarea, ejecute el módulo y entregue el resultado a BMC-O.

El criterio se considera satisfecho cuando el flujo completo funciona de extremo a extremo: creación de la tarea, asignación y atención por BMC-S, ejecución del módulo y recepción del resultado en BMC-O.

## Escalamiento posterior

Una vez satisfecho el escenario mínimo, se aumentará el número de instancias BMC-S, simulando múltiples dispositivos, para demostrar la capacidad de BMC-O de orquestar la distribución y atención de tareas entre varias instancias.

## Alcance y exclusiones del MVP

El objetivo es demostrar el flujo esencial de orquestación y ejecución distribuida. No se incorporarán como requisitos para alcanzar este hito:

- Identidad adicional de instancias o dispositivos.
- Estados o modelos de ciclo de vida adicionales.
- Firmas criptográficas.
- Mecanismos avanzados de verificación.
- Otras complejidades secundarias que no sean indispensables para completar el escenario de aceptación.

Estas exclusiones delimitan el alcance del MVP; no constituyen una decisión de eliminar permanentemente dichas capacidades ni impiden evaluarlas en etapas posteriores.
