"""Explicit, local-only collection of basic host inventory.

This module does not transmit the collected information or contact BMC-O.
The caller is responsible for invoking it with the device owner's authorization.
"""
from __future__ import annotations

import os
import platform
import socket
import typing

from .entity import (
    HardwareProfile,
    NetworkInterfaceProfile,
    NetworkProfile,
    OperativeSystem,
    Profile,
    SoftwareProfile,
)


def _operative_system() -> OperativeSystem:
    system = platform.system().lower()
    if "windows" in system:
        return OperativeSystem.WINDOWS
    if "linux" in system:
        if "ANDROID_ROOT" in os.environ or "ANDROID_DATA" in os.environ:
            return OperativeSystem.TERMUX
        return OperativeSystem.LINUX
    if "darwin" in system:
        return OperativeSystem.MAC
    return OperativeSystem.OTHER


def _ram_bytes() -> typing.Optional[int]:
    if hasattr(os, "sysconf"):
        try:
            pages = os.sysconf("SC_PHYS_PAGES")
            page_size = os.sysconf("SC_PAGE_SIZE")
            if pages > 0 and page_size > 0:
                return int(pages * page_size)
        except (OSError, ValueError, TypeError):
            pass
    return None


def _network_interfaces() -> NetworkProfile:
    found: dict[str, set[str]] = {}
    try:
        import psutil

        for name, entries in psutil.net_if_addrs().items():
            addresses = {
                entry.address.split("%", 1)[0]
                for entry in entries
                if entry.address and entry.family in (socket.AF_INET, socket.AF_INET6)
            }
            found[name] = addresses
    except ImportError:
        hostname = socket.gethostname()
        try:
            for result in socket.getaddrinfo(hostname, None):
                address = result[4][0].split("%", 1)[0]
                found.setdefault("hostname", set()).add(address)
        except socket.gaierror:
            pass

    return NetworkProfile(interfaces=[
        NetworkInterfaceProfile(name=name, addresses=sorted(addresses))
        for name, addresses in sorted(found.items())
    ])


def collect_profile() -> Profile:
    """Collect a point-in-time host profile locally; no network transmission occurs."""
    software = SoftwareProfile(
        operative_system=_operative_system(),
        version=platform.release(),
        details=platform.platform(),
        hostname=socket.gethostname(),
    )
    hardware = HardwareProfile(
        ram_bytes=_ram_bytes(),
        cpu=platform.processor() or None,
        gpu=None,
    )
    return Profile(
        software_profile=software,
        hardware_profile=hardware,
        network_profile=_network_interfaces(),
    )


if __name__ == "__main__":
    import json
    print(json.dumps(collect_profile().to_dict(), indent=2, ensure_ascii=False))
