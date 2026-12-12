# Modelo de perfil

Profile agrupa tres subperfiles asociados a una Entity:

- **Software:** sistema operativo, versión, descripción de plataforma y hostname.
- **Hardware:** memoria RAM total en bytes, CPU y GPU (opcionales cuando el sistema no permite identificarlos).
- **Red:** interfaces y direcciones IPv4/IPv6 locales.

## Recopilación local

El módulo src/profile_collector.py expone collect_profile() y puede ejecutarse directamente:

    python -m src.profile_collector

La recopilación es puntual y local. El módulo no transmite los datos ni contacta con BMC-O. La detección de interfaces usa psutil si está instalado; sin él, recurre a la resolución local del hostname y puede devolver menos información. La GPU queda como desconocida salvo que se incorpore posteriormente un proveedor específico.

## Serialización

Profile, sus subperfiles y Entity implementan to_dict()/from_dict(); Identity y Entity también implementan to_json()/from_json().
