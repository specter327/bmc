"""Authenticated UDP broadcast discovery for BMC-O.

The discovery protocol only advertises the BMC-O Application API. It does not
provide task, execution, or administrative commands.
"""
from __future__ import annotations

import hashlib
import hmac
import ipaddress
import json
import os
import secrets
import socket
import threading
import time
from urllib.parse import urlparse
from dataclasses import dataclass
from typing import Any

import psutil


PROTOCOL = "bmc-discovery"
PROTOCOL_VERSION = 1
DISCOVERY_PORT = 37020
DEFAULT_API_PORT = 12221
MAX_PACKET_SIZE = 4096
MAX_CLOCK_SKEW = 30


class DiscoveryError(RuntimeError):
    """Raised when discovery cannot be completed safely."""


def _key(secret: str | bytes) -> bytes:
    value = secret.encode("utf-8") if isinstance(secret, str) else secret
    if len(value) < 32:
        raise ValueError("Discovery secret must contain at least 32 bytes")
    return value


def _canonical(payload: dict[str, Any]) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()


def _sign(payload: dict[str, Any], secret: bytes) -> str:
    return hmac.new(secret, _canonical(payload), hashlib.sha256).hexdigest()


def _signed(payload: dict[str, Any], secret: bytes) -> dict[str, Any]:
    message = dict(payload)
    message["signature"] = _sign(payload, secret)
    return message


def _verify(message: dict[str, Any], secret: bytes) -> bool:
    signature = message.get("signature")
    if not isinstance(signature, str):
        return False
    unsigned = {key: value for key, value in message.items() if key != "signature"}
    return hmac.compare_digest(signature, _sign(unsigned, secret))


def _interface_broadcasts() -> list[tuple[str, str]]:
    """Return (local IPv4, broadcast IPv4) for active broadcast interfaces."""
    results: set[tuple[str, str]] = set()
    stats = psutil.net_if_stats()
    for interface, addresses in psutil.net_if_addrs().items():
        status = stats.get(interface)
        if status is None or not status.isup:
            continue
        for address in addresses:
            if address.family != socket.AF_INET or not address.address:
                continue
            try:
                local = ipaddress.IPv4Address(address.address)
                if local.is_loopback or local.is_link_local:
                    continue
                if address.broadcast:
                    broadcast = ipaddress.IPv4Address(address.broadcast)
                elif address.netmask:
                    network = ipaddress.IPv4Network(
                        f"{address.address}/{address.netmask}", strict=False
                    )
                    broadcast = network.broadcast_address
                else:
                    continue
                if local != broadcast:
                    results.add((str(local), str(broadcast)))
            except (ipaddress.AddressValueError, ipaddress.NetmaskValueError):
                continue
    return sorted(results)


@dataclass(frozen=True)
class OrchestratorEndpoint:
    api_url: str
    instance_id: str
    api_version: int
    address: str


class BMCODiscoveryServer:
    """Answer authenticated discovery requests on local IPv4 broadcasts."""

    def __init__(
        self,
        api_port: int | None = None,
        discovery_port: int = DISCOVERY_PORT,
        secret: str | bytes | None = None,
        instance_id: str | None = None,
    ) -> None:
        configured_secret = secret or os.environ.get("BMC_DISCOVERY_SECRET")
        if not configured_secret:
            raise ValueError("BMC_DISCOVERY_SECRET must be configured")
        self._secret = _key(configured_secret)
        self.api_port = int(api_port or os.environ.get("BMC_O_API_PORT", DEFAULT_API_PORT))
        self.discovery_port = int(discovery_port)
        self.instance_id = instance_id or os.environ.get(
            "BMC_O_INSTANCE_ID", "bmc-o"
        )
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._socket: socket.socket | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("", self.discovery_port))
        sock.settimeout(0.5)
        self._socket = sock
        self._thread = threading.Thread(
            target=self._serve, name="bmc-o-discovery", daemon=True
        )
        self._thread.start()

    def _serve(self) -> None:
        assert self._socket is not None
        while not self._stop.is_set():
            try:
                packet, peer = self._socket.recvfrom(MAX_PACKET_SIZE)
            except socket.timeout:
                continue
            except OSError:
                if self._stop.is_set():
                    break
                raise
            try:
                request = json.loads(packet.decode("utf-8"))
                if not isinstance(request, dict):
                    continue
                if request.get("protocol") != PROTOCOL:
                    continue
                if request.get("protocol_version") != PROTOCOL_VERSION:
                    continue
                if request.get("kind") != "discover":
                    continue
                if abs(time.time() - float(request.get("timestamp", 0))) > MAX_CLOCK_SKEW:
                    continue
                if not _verify(request, self._secret):
                    continue
                nonce = request.get("nonce")
                if not isinstance(nonce, str) or len(nonce) < 16:
                    continue

                route = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                try:
                    route.connect(peer)
                    local_address = route.getsockname()[0]
                finally:
                    route.close()
                response = {
                    "protocol": PROTOCOL,
                    "protocol_version": PROTOCOL_VERSION,
                    "kind": "announce",
                    "nonce": nonce,
                    "timestamp": int(time.time()),
                    "application": "BMC-O",
                    "instance_id": self.instance_id,
                    "api_version": 1,
                    "api_url": f"http://{local_address}:{self.api_port}",
                }
                self._socket.sendto(
                    json.dumps(_signed(response, self._secret)).encode("utf-8"),
                    peer,
                )
            except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError):
                continue

    def stop(self) -> None:
        self._stop.set()
        if self._socket is not None:
            self._socket.close()
            self._socket = None
        if self._thread is not None:
            self._thread.join(timeout=2)
            self._thread = None


def discover_bmc_o(
    secret: str | bytes | None = None,
    timeout: float = 2.0,
    discovery_port: int = DISCOVERY_PORT,
) -> list[OrchestratorEndpoint]:
    """Discover BMC-O on each active IPv4 broadcast-capable interface."""
    configured_secret = secret or os.environ.get("BMC_DISCOVERY_SECRET")
    if not configured_secret:
        raise ValueError("BMC_DISCOVERY_SECRET must be configured")
    key = _key(configured_secret)
    interfaces = _interface_broadcasts()
    if not interfaces:
        raise DiscoveryError("No active IPv4 broadcast-capable interface found")

    found: dict[str, OrchestratorEndpoint] = {}
    for local_address, broadcast_address in interfaces:
        nonce = secrets.token_hex(24)
        request = _signed(
            {
                "protocol": PROTOCOL,
                "protocol_version": PROTOCOL_VERSION,
                "kind": "discover",
                "nonce": nonce,
                "timestamp": int(time.time()),
            },
            key,
        )
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.bind((local_address, 0))
            sock.settimeout(max(0.1, timeout))
            sock.sendto(
                json.dumps(request).encode("utf-8"),
                (broadcast_address, discovery_port),
            )
            deadline = time.monotonic() + max(0.1, timeout)
            while time.monotonic() < deadline:
                try:
                    packet, peer = sock.recvfrom(MAX_PACKET_SIZE)
                except socket.timeout:
                    break
                try:
                    response = json.loads(packet.decode("utf-8"))
                    if not isinstance(response, dict):
                        continue
                    if response.get("protocol") != PROTOCOL:
                        continue
                    if response.get("protocol_version") != PROTOCOL_VERSION:
                        continue
                    if response.get("kind") != "announce":
                        continue
                    if response.get("application") != "BMC-O":
                        continue
                    if response.get("nonce") != nonce or not _verify(response, key):
                        continue
                    if abs(time.time() - float(response.get("timestamp", 0))) > MAX_CLOCK_SKEW:
                        continue
                    api_url = response.get("api_url")
                    instance_id = response.get("instance_id")
                    api_version = response.get("api_version")
                    parsed = urlparse(api_url)
                    if (
                        parsed.scheme != "http"
                        or not parsed.hostname
                        or not isinstance(instance_id, str)
                        or not instance_id
                        or not isinstance(api_version, int)
                    ):
                        continue
                    endpoint = OrchestratorEndpoint(
                        api_url=api_url,
                        instance_id=instance_id,
                        api_version=api_version,
                        address=peer[0],
                    )
                    found[instance_id] = endpoint
                except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError):
                    continue
        finally:
            sock.close()
    return list(found.values())
