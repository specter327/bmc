"""Local host profile collection. No network transmission is performed."""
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

UNKNOWN = "UNKNOWN"


def _operative_system() -> OperativeSystem:
    system = platform.system().lower()
    if system == "windows":
        return OperativeSystem.WINDOWS
    if system == "darwin":
        return OperativeSystem.MAC
    if system == "linux":
        # Termux is Android-based; require its characteristic environment,
        # not merely the presence of generic Android variables.
        prefix = os.environ.get("PREFIX", "")
        if os.environ.get("TERMUX_VERSION") or prefix.startswith("/data/data/com.termux/"):
            return OperativeSystem.TERMUX
        return OperativeSystem.LINUX
    return OperativeSystem.UNKNOWN


def _linux_release() -> dict[str, str]:
    if platform.system().lower() != "linux":
        return {"ID": UNKNOWN, "PRETTY_NAME": UNKNOWN}
    try:
        values = {}
        with open("/etc/os-release", encoding="utf-8") as stream:
            for line in stream:
                if "=" in line:
                    key, value = line.rstrip().split("=", 1)
                    values[key] = value.strip().strip('"').strip("'")
        return {
            "ID": values.get("ID", UNKNOWN).lower() or UNKNOWN,
            "PRETTY_NAME": values.get("PRETTY_NAME", UNKNOWN) or UNKNOWN,
        }
    except (OSError, UnicodeError):
        return {"ID": UNKNOWN, "PRETTY_NAME": UNKNOWN}


def _ram_bytes() -> typing.Union[int, str]:
    if hasattr(os, "sysconf"):
        try:
            pages = os.sysconf("SC_PHYS_PAGES")
            page_size = os.sysconf("SC_PAGE_SIZE")
            if pages > 0 and page_size > 0:
                return int(pages * page_size)
        except (OSError, ValueError, TypeError):
            pass
    # Windows support via the standard library.
    if platform.system().lower() == "windows":
        try:
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            status = MEMORYSTATUSEX()
            status.dwLength = ctypes.sizeof(status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return int(status.ullTotalPhys)
        except (AttributeError, OSError, TypeError):
            pass
    return UNKNOWN


def _network_interfaces() -> NetworkProfile:
    try:
        import psutil
    except ImportError:
        return NetworkProfile(interfaces=[
            NetworkInterfaceProfile(name=UNKNOWN, addresses=[UNKNOWN])
        ])

    interfaces = []
    try:
        for name, entries in sorted(psutil.net_if_addrs().items()):
            addresses = sorted({
                entry.address.split("%", 1)[0]
                for entry in entries
                if entry.address and entry.family in (socket.AF_INET, socket.AF_INET6)
            })
            interfaces.append(NetworkInterfaceProfile(
                name=name or UNKNOWN,
                addresses=addresses or [UNKNOWN],
            ))
    except (OSError, AttributeError):
        return NetworkProfile(interfaces=[
            NetworkInterfaceProfile(name=UNKNOWN, addresses=[UNKNOWN])
        ])

    return NetworkProfile(interfaces=interfaces or [
        NetworkInterfaceProfile(name=UNKNOWN, addresses=[UNKNOWN])
    ])


def collect_profile(role: str = "BMC-S") -> Profile:
    """Collect local inventory for BMC-S or BMC-O.

    BMC-O is supported only on Ubuntu. BMC-S recognizes Windows, GNU/Linux,
    macOS and Termux. Unknown/unavailable fields are explicitly UNKNOWN.
    """
    role = role.upper()
    os_type = _operative_system()

    linux_release = _linux_release()
    if role == "BMC-O":
        if os_type != OperativeSystem.LINUX or linux_release["ID"] != "ubuntu":
            raise RuntimeError("BMC-O compatibility is limited to Ubuntu")
    elif role == "BMC-S":
        if os_type not in {
            OperativeSystem.WINDOWS,
            OperativeSystem.LINUX,
            OperativeSystem.MAC,
            OperativeSystem.TERMUX,
        }:
            raise RuntimeError("Unsupported BMC-S operating system")
    else:
        raise ValueError("role must be BMC-O or BMC-S")

    hostname = socket.gethostname() or UNKNOWN
    release = platform.release() or UNKNOWN
    details = platform.platform() or UNKNOWN
    if os_type == OperativeSystem.LINUX:
        details = linux_release["PRETTY_NAME"]

    software = SoftwareProfile(
        operative_system=os_type,
        version=release,
        details=details,
        hostname=hostname,
    )
    hardware = HardwareProfile(
        ram_bytes=_ram_bytes(),
        cpu=platform.processor() or UNKNOWN,
        gpu=UNKNOWN,
    )
    return Profile(
        software_profile=software,
        hardware_profile=hardware,
        network_profile=_network_interfaces(),
    )


if __name__ == "__main__":
    import argparse
    import json

    parser = argparse.ArgumentParser()
    parser.add_argument("--role", choices=("BMC-O", "BMC-S"), default="BMC-S")
    args = parser.parse_args()
    print(json.dumps(collect_profile(args.role).to_dict(), indent=2, ensure_ascii=False))
