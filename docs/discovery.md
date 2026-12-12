# Descubrimiento dinámico de BMC-O

## Propósito y alcance

El descubrimiento permite que BMC-S localice la API de aplicación de una instancia BMC-O en una red IPv4 local. El primer escenario previsto es USB tethering entre un computador y un dispositivo Termux.

No se descubren ni ejecutan tareas mediante UDP. El protocolo únicamente anuncia la identidad de aplicación y el endpoint HTTP de BMC-O.

## Transporte

- UDP broadcast IPv4, puerto predeterminado `37020/udp`.
- BMC-O escucha en las interfaces IPv4 locales.
- BMC-S enumera interfaces IPv4 activas con capacidad broadcast y envía una solicitud por cada interfaz.
- BMC-O obtiene la dirección local de retorno usando la ruta hacia el emisor; no anuncia una IP fija.
- API HTTP predeterminada: puerto `12221`, configurable en BMC-O.

En el escenario de prueba, el computador tiene `10.202.154.93/24` y el celular `10.202.154.100/24`. Esas direcciones no se codifican en el protocolo.

## Autenticación y validación

Cada mensaje incluye HMAC-SHA256 calculado sobre JSON canónico. La clave se configura mediante `BMC_DISCOVERY_SECRET` y debe contener al menos 32 bytes. El cliente valida:

- Firma HMAC.
- Identificador de protocolo y versión.
- Tipo de mensaje y aplicación `BMC-O`.
- Nonce aleatorio de la solicitud, para impedir respuestas no solicitadas/reproducidas.
- Marca temporal con tolerancia de 30 segundos.
- Esquema básico del endpoint y versión de API.

La misma clave debe instalarse explícitamente en ambos dispositivos a través de un canal seguro. No debe incluirse en el repositorio ni transmitirse por UDP. HMAC autentica a los participantes que comparten la clave; no sustituye TLS para el tráfico HTTP de la API.

## Configuración

Generar una clave fuera del repositorio:

```sh
python -c "import secrets; print(secrets.token_hex(32))"
```

Configurar el mismo valor como `BMC_DISCOVERY_SECRET` en ambos dispositivos. En BMC-O, configurar también `BMC_O_INSTANCE_ID` si se desea una identidad estable y `BMC_O_API_PORT` para el puerto de la API.

## Integración

El servicio `BMCODiscoveryServer` debe iniciarse y detenerse dentro del ciclo de vida de BMC-O, junto con su ASGIServer. BMC-S invoca `discover_bmc_o()` y usa el endpoint devuelto como destino de su cliente de API.

Esta entrega proporciona el componente de protocolo reutilizable. La composición de aplicación documentada todavía no está implementada en el repositorio, por lo que el arranque automático en los entrypoints BMC-O/BMC-S queda pendiente de esa integración.

## Dependencias y límites

Requiere `psutil` para enumerar interfaces IPv4 multiplataforma. El alcance de implementación actual se limita a redes IPv4 broadcast y a la primera prueba en Termux/GNU/Linux. Redes aisladas de clientes, VPN, redes móviles del operador y redes que bloqueen broadcast no son descubiertas por este mecanismo.
