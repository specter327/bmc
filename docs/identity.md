# Modelo de Identidad

## Propósito

BMC utilizará un modelo de identidad compuesto por dos elementos complementarios:

1. **Identidad lógica:** un identificador UUIDv7 que identifica de forma estable a una entidad.
2. **Identidad criptográfica:** una identidad basada en claves Ed25519, utilizada para demostrar el control de una clave privada y verificar firmas.

La identidad será un concepto transversal del ecosistema BMC. Podrá utilizarse para identificar entidades, autenticar participantes, atribuir operaciones y respaldar mecanismos de autorización entre componentes.

## Identidad lógica: UUIDv7

Cada entidad que requiera identidad dentro de BMC tendrá un identificador lógico UUIDv7.

El identificador lógico:

- Identifica a la entidad dentro de los registros y contratos de BMC.
- Se conserva durante el ciclo de vida de la entidad; no debe cambiar en cada conexión o ejecución.
- Puede utilizarse como referencia en tareas, campañas, perfiles, registros y eventos de auditoría.
- No es un secreto ni demuestra por sí mismo la autenticidad de quien lo presenta.
- No concede pertenencia ni autorización dentro de un ecosistema.

Conocer o presentar un UUIDv7 no demuestra que el emisor controle la entidad identificada.

## Identidad criptográfica: Ed25519

La identidad criptográfica utilizará Ed25519:

- La **clave privada** permite generar firmas y debe permanecer bajo el control de su titular.
- La **clave pública** permite verificar las firmas correspondientes y puede distribuirse a los componentes que necesiten validar la identidad.
- La identidad criptográfica se asociará con la identidad lógica UUIDv7 de la entidad. En el modelo de datos, la clave pública podrá representarse mediante `cryptographic_public_key`; su ausencia indica que la provisión criptográfica todavía no se ha completado. La clave privada nunca forma parte del objeto Identity serializado ni de los datos persistidos de Entity.

La firma permite verificar que un contenido firmado no fue alterado y que fue firmado por quien controla la clave privada asociada a la clave pública verificada. No cifra el contenido ni demuestra que las afirmaciones firmadas sean verdaderas.

La protección, almacenamiento, rotación y revocación de claves deberán definirse en el diseño del ciclo de vida de identidad. Las claves privadas no deben incluirse en repositorios, registros de auditoría ni mensajes destinados a otros componentes.

## Firmas y tokens de autorización

BMC podrá utilizar firmas Ed25519 para emitir y verificar tokens de autorización.

Un token firmado podrá vincular una autorización con una identidad lógica y delimitar las operaciones permitidas. La firma permite verificar la procedencia e integridad del token; el contenido del token y las reglas del verificador determinan si la operación está autorizada.

Entre los usos previstos se encuentra el acceso de instancias BMC-S autorizadas a CapabilitySource, sin compartir con ellas la credencial administrativa de BMC-O.

La validación de un token deberá considerar, conforme al contrato que se defina, la confianza en la clave del emisor, la identidad del sujeto, el servicio destinatario, los permisos concedidos y su vigencia. La firma válida, por sí sola, no implica que cualquier operación solicitada esté autorizada.

El formato del token, sus campos, el emisor, la audiencia, los periodos de validez, el procedimiento de distribución y las reglas de revocación todavía no están definidos. No se presupone JWT ni otro formato concreto.

## Aplicación en el ecosistema

El modelo de identidad podrá respaldar, entre otros, los siguientes usos:

- Identificación lógica de BMC-O, BMC-S, CapabilitySource, KnowledgeSource y generadores.
- Autenticación de participantes ante las API de BMC.
- Autorización de operaciones administrativas y de usuario en CapabilitySource.
- Atribución de solicitudes, tareas, resultados y eventos de auditoría.
- Verificación de firmas en mensajes o tokens entre componentes.

La pertenencia a un ecosistema BMC requiere autorización explícita. La existencia de un UUIDv7 o de una clave Ed25519 válida no incorpora automáticamente una entidad a un ecosistema. Cada ecosistema debe establecer qué identidades y claves acepta como confiables.

## Relación con CapabilitySource

CapabilitySource distingue actualmente los roles `admin` y `user`: BMC-O utiliza `admin`, mientras que BMC-S utiliza `user`. El mecanismo para habilitar el acceso de servidores autorizados está pendiente de definición.

Los tokens firmados con Ed25519 constituyen un mecanismo previsto para respaldar ese acceso. El diseño deberá establecer cómo se emiten, cómo obtiene CapabilitySource las claves públicas de confianza y cómo se delimitan los permisos de cada token. Esta especificación no afirma que dicho mecanismo esté implementado.

## Estado y alcance

Este documento fija el modelo conceptual de identidad lógica UUIDv7 e identidad criptográfica Ed25519 como dirección arquitectónica de BMC.

La implementación del sistema de identidad, la gestión de claves y los tokens de autorización permanece pendiente. **La identidad y las firmas no forman parte del criterio de aceptación del MVP** definido en [mvp.md](mvp.md). Su exclusión del MVP no implica que se descarten para etapas posteriores.

## Decisiones pendientes

Antes de implementar el sistema deberán definirse:

- El procedimiento de provisión criptográfica y quién registra o vincula la clave pública Ed25519 con el UUIDv7. Toda instancia válida de `Entity` debe contener obligatoriamente un objeto `Identity`; la provisión de su clave pública Ed25519 queda pendiente de implementación.
- Quién emite o registra las identidades y vincula UUIDv7 con claves públicas.
- Cómo se generan, protegen, distribuyen, rotan y revocan las claves.
- Cómo se establece y actualiza la confianza entre componentes de un mismo ecosistema.
- Qué componente emite los tokens y qué claves utiliza para firmarlos.
- El formato y los campos de los tokens, sus destinatarios, permisos y vigencia.
- Cómo se revocan o invalidan tokens y claves comprometidas.
- Qué información de identidad y claves públicas conserva KnowledgeSource u otro componente.


## Relación con Entity

Toda `Entity` válida debe contener obligatoriamente:
- `identity`: instancia de Identity.
- `profile`: instancia de Profile.
- `role`: `ORCHESTRATOR` o `SERVER`.

La identidad lógica UUIDv7 es obligatoria en Identity. El campo de clave pública Ed25519 está previsto en el modelo de datos, pero la generación, provisión, almacenamiento seguro y verificación criptográfica no se consideran implementados por ese campo.
