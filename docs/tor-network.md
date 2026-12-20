# Evaluación hipotética de Tor para BMC

## 1. Estado de esta propuesta

Este documento registra una línea de evaluación arquitectónica, no una decisión de adopción ni una especificación de despliegue.

El uso de Tor en BMC es **hipotético**. No forma parte del MVP, no modifica el esquema de conectividad actualmente implementado y no autoriza a asumir que BMC-O, BMC-S o CapabilitySource ya pueden operar sobre Tor.

El interés planteado es estudiar privacidad de red para las comunicaciones del ecosistema y reducir la exposición innecesaria de información sobre la ubicación de sus componentes. Esta motivación debe analizarse separadamente de cualquier objetivo de impedir atribución, investigación o rendición de cuentas.

## 2. Contexto arquitectónico

BMC está compuesto, entre otros elementos, por:

- **BMC-O:** orquesta tareas y campañas; no ejecuta los módulos de las tareas.
- **BMC-S:** atiende y ejecuta tareas compatibles y reporta resultados a BMC-O.
- **CapabilitySource:** repositorio autoritativo de módulos, artefactos y contratos.
- **KnowledgeSource:** fuente persistente del conocimiento operativo, consumida por BMC-O. BMC-S no necesita conectarse directamente a ella.

Cada despliegue constituye un ecosistema BMC independiente. La evaluación de privacidad de red debe respetar esa separación: no existe una red BMC global ni una relación implícita entre ecosistemas.

La separación entre orquestación y ejecución reduce la responsabilidad de ejecución directa de BMC-O, pero no elimina su importancia como componente de control. BMC-O administra tareas, campañas y relaciones operativas, y depende de la disponibilidad e integridad de sus servicios y de KnowledgeSource.

## 3. Tor: conceptos relevantes

Tor es una red de comunicaciones orientada a reducir la vinculación directa entre origen y destino mediante relés. Los servicios onion permiten publicar servicios accesibles dentro de Tor sin revelar a sus clientes la dirección IP de red convencional del servicio.

A nivel conceptual, Tor puede aportar propiedades de privacidad de transporte y separación entre la identidad de red pública y el servicio lógico. Estas propiedades no equivalen a anonimato absoluto ni sustituyen los controles de seguridad de las aplicaciones.

Este documento se limita a describir esas propiedades y sus límites. No define una topología operativa, instrucciones de configuración, mecanismos de descubrimiento ni procedimientos para ocultar la infraestructura o impedir su atribución.

## 4. Objetivos de privacidad que deben distinguirse

La evaluación debe separar al menos los siguientes objetivos:

- **Privacidad de ubicación de red:** reducir la exposición de direcciones IP y datos de ubicación de los servicios.
- **Privacidad de comunicación:** reducir la información que terceros pueden observar sobre los extremos y el contenido de las comunicaciones.
- **Minimización de metadatos:** limitar la recopilación y conservación de información operativa que no sea necesaria.
- **Confidencialidad:** impedir que terceros no autorizados lean los datos transmitidos o almacenados.
- **Autenticidad e integridad:** permitir que cada componente valide la procedencia y la integridad de los mensajes relevantes.
- **Autorización:** limitar las operaciones que cada participante puede realizar dentro de su ecosistema.

Tor se relaciona principalmente con privacidad de transporte y ubicación de red. No resuelve por sí solo los demás objetivos.

## 5. Límites y amenazas

Tor no debe considerarse una garantía de anonimato absoluto. Entre sus límites relevantes se encuentran:

- La correlación temporal y volumétrica del tráfico puede revelar patrones, aunque no se conozca directamente el contenido.
- Los extremos de comunicación pueden revelar información mediante sus propios registros, errores, identificadores o comportamiento.
- Una aplicación puede exponer datos identificativos aunque el transporte utilice una red de privacidad.
- El compromiso de BMC-O, BMC-S, CapabilitySource o del sistema operativo puede exponer datos disponibles en ese extremo.
- Tor no evita que un participante autorizado abuse de sus permisos.
- Tor no demuestra que una tarea se haya ejecutado ni que el resultado reportado sea veraz.
- Tor no reemplaza TLS, la gestión segura de credenciales, la autorización, el endurecimiento de sistemas ni la protección de KnowledgeSource.
- La disponibilidad, latencia y comportamiento de red pueden diferir de una conexión IP convencional y afectar los tiempos de operación.

La protección de la comunicación debe evaluarse de extremo a extremo, incluyendo aplicación, transporte, almacenamiento, registros y administración de credenciales.

## 6. Relación con los componentes BMC

### 6.1 BMC-O

BMC-O continúa siendo el componente de orquestación y no ejecuta módulos de tareas. Esa separación limita su superficie funcional respecto de la ejecución, pero no elimina la necesidad de proteger la API, los datos operativos, las credenciales y la disponibilidad del orquestador.

### 6.2 BMC-S

BMC-S es un participante del ecosistema y ejecuta los módulos que tiene instalados y que son compatibles con las tareas que atiende. La privacidad de transporte no debe confundirse con confianza automática en los resultados o en el comportamiento del servidor.

### 6.3 CapabilitySource

CapabilitySource mantiene el catálogo y los artefactos de módulos, con roles diferenciados para BMC-O y BMC-S. Su autenticación y autorización siguen siendo necesarias independientemente del transporte utilizado.

### 6.4 KnowledgeSource

KnowledgeSource continúa siendo la fuente persistente del conocimiento operativo y solo BMC-O necesita conectarse a ella. Una tecnología de privacidad de red no cambia esta relación ni sustituye los controles de acceso y protección de la base de datos.

## 7. Comparación conceptual con otras capas de seguridad

Las tecnologías siguientes tienen objetivos distintos y no son sustitutos directos:

| Tecnología o mecanismo | Propósito principal | No proporciona por sí solo |
|---|---|---|
| Tor | Privacidad de transporte y separación de la ubicación de red del servicio | Autorización BMC, veracidad de resultados o protección de extremos |
| TLS | Confidencialidad e integridad del canal, con autenticación según el modo utilizado | Anonimato de red o autorización funcional |
| mTLS | Autenticación mutua de extremos TLS | Prueba de que una tarea se ejecutó correctamente |
| WireGuard y redes privadas equivalentes | Conectividad privada entre pares autorizados | Anonimato frente a los operadores de la red o terceros con visibilidad suficiente |
| Controles de acceso BMC | Autorización de operaciones y separación de roles | Privacidad del transporte |

Una arquitectura segura requiere evaluar las capas en función de sus amenazas y no asumir que una sola tecnología cubre todas las propiedades.

## 8. Criterios para una evaluación futura

Antes de adoptar cualquier tecnología de privacidad de red, deberán documentarse y evaluarse:

1. El modelo de amenazas y los observadores frente a los que se busca privacidad.
2. Los datos y metadatos que cada componente necesita intercambiar.
3. La minimización de datos en mensajes, registros y almacenamiento.
4. La autenticación, autorización y protección de credenciales.
5. La confidencialidad e integridad de extremo a extremo.
6. La disponibilidad, latencia y comportamiento ante fallos.
7. El impacto sobre la operación, diagnóstico y soporte de los ecosistemas.
8. Las obligaciones de administración, consentimiento y rendición de cuentas de cada operador.

Cualquier evaluación debe mantener la capacidad de administrar y auditar el propio ecosistema, sin recopilar información personal que no sea necesaria.

## 9. Estado y relación con el MVP

- **Estado:** planteamiento hipotético; pendiente de evaluación.
- **Adopción de Tor:** no decidida.
- **Implementación:** no especificada ni realizada por este documento.
- **MVP:** excluido. El criterio del MVP continúa siendo el definido en [mvp.md](mvp.md).
- **Conectividad actual:** no se modifica por esta propuesta.
- **Arquitectura actual:** BMC-O, BMC-S, CapabilitySource y KnowledgeSource conservan las responsabilidades documentadas en [application-architecture.md](application-architecture.md), [capability-source.md](capability-source.md) y [knowledge-source.md](knowledge-source.md).

Este documento podrá actualizarse cuando exista una decisión explícita sobre el modelo de privacidad de red y sus requisitos verificables.
