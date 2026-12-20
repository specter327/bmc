#!/usr/bin/env python3
"""Persistent BMC-S worker: claims compatible tasks and executes local modules."""
from __future__ import annotations

import argparse
import json
import platform
import socket
import ssl
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit
import uuid

from src.capability_source import CapabilitySource
from src.modules.get import GetModule

DEFAULT_ORCHESTRATOR = "https://unexpelled-naissant-meta.ngrok-free.dev"
MODULE_IDENTIFICATION = "01a26964-892f-7be8-b532-3d64f20b6ad7"
MODULE_VERSION = 2
MAX_RESPONSE = 96 * 1024
MAX_HEADER = 16 * 1024


def request_json(base_url, path, payload=None, timeout=10):
    """Send one bounded HTTP(S) request over a direct TCP socket."""
    method = "POST" if payload is not None else "GET"
    parsed = urlsplit(base_url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise RuntimeError("BMC-O endpoint must use http:// or https://")
    if parsed.username is not None or parsed.password is not None:
        raise RuntimeError("Credentials in the BMC-O URL are not supported")
    host = parsed.hostname
    secure = parsed.scheme == "https"
    port = parsed.port or (443 if secure else 80)
    if parsed.path not in ("", "/") or parsed.query or parsed.fragment:
        raise RuntimeError("BMC-O base URL must contain only scheme, host and port")

    body = json.dumps(payload, separators=(",", ":")).encode("utf-8") if payload is not None else b""
    host_header = f"[{host}]" if ":" in host else host
    if (secure and port != 443) or (not secure and port != 80):
        host_header += f":{port}"
    request = (
        f"{method} {path} HTTP/1.1\r\n"
        f"Host: {host_header}\r\n"
        "Accept: application/json\r\n"
        "Accept-Encoding: identity\r\n"
        "ngrok-skip-browser-warning: true\r\n"
        "Connection: close\r\n"
    ).encode("ascii")
    if payload is not None:
        request += (
            b"Content-Type: application/json\r\n"
            + f"Content-Length: {len(body)}\r\n".encode("ascii")
        )
    request += b"\r\n" + body

    try:
        with socket.create_connection((host, port), timeout=timeout) as connection:
            connection.settimeout(timeout)
            if secure:
                context = ssl.create_default_context()
                sock = context.wrap_socket(connection, server_hostname=host)
            else:
                sock = connection
            sock.settimeout(timeout)
            sock.sendall(request)

            received = bytearray()
            header_end = -1
            while header_end < 0:
                chunk = sock.recv(4096)
                if not chunk:
                    raise RuntimeError(f"{method} {path}: connection closed before HTTP headers")
                received.extend(chunk)
                if len(received) > MAX_HEADER + MAX_RESPONSE:
                    raise RuntimeError(f"{method} {path}: response exceeds configured limit")
                header_end = received.find(b"\r\n\r\n")
                if header_end < 0 and len(received) > MAX_HEADER:
                    raise RuntimeError(f"{method} {path}: HTTP headers exceed configured limit")

            header_bytes = bytes(received[:header_end])
            body_bytes = bytes(received[header_end + 4:])
            try:
                header_lines = header_bytes.decode("iso-8859-1").split("\r\n")
                status_parts = header_lines[0].split(" ", 2)
                if len(status_parts) < 2 or not status_parts[0].startswith("HTTP/"):
                    raise ValueError("invalid status line")
                status = int(status_parts[1])
                headers = {}
                for line in header_lines[1:]:
                    if ":" not in line:
                        raise ValueError("invalid header")
                    key, value = line.split(":", 1)
                    headers[key.strip().lower()] = value.strip()
            except (UnicodeDecodeError, ValueError) as exc:
                raise RuntimeError(f"{method} {path}: malformed HTTP response headers") from exc

            if "transfer-encoding" in headers:
                if headers["transfer-encoding"].lower() != "chunked":
                    raise RuntimeError(f"{method} {path}: unsupported Transfer-Encoding")
                # BMC-O currently sends Content-Length; reject unexpected framing rather
                # than risk interpreting an incomplete or ambiguous response.
                raise RuntimeError(f"{method} {path}: unexpected chunked response")
            content_length = headers.get("content-length")
            if content_length is not None:
                try:
                    expected = int(content_length)
                except ValueError as exc:
                    raise RuntimeError(f"{method} {path}: invalid Content-Length") from exc
                if expected < 0 or expected > MAX_RESPONSE:
                    raise RuntimeError(f"{method} {path}: response exceeds configured limit")
                while len(body_bytes) < expected:
                    chunk = sock.recv(min(4096, expected - len(body_bytes)))
                    if not chunk:
                        raise RuntimeError(f"{method} {path}: incomplete HTTP response body")
                    body_bytes += chunk
                body_bytes = body_bytes[:expected]
            else:
                while True:
                    chunk = sock.recv(4096)
                    if not chunk:
                        break
                    body_bytes += chunk
                    if len(body_bytes) > MAX_RESPONSE:
                        raise RuntimeError(f"{method} {path}: response exceeds configured limit")

        if status == 204 or not body_bytes:
            return status, None
        try:
            return status, json.loads(body_bytes.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise RuntimeError(f"{method} {path}: BMC-O returned invalid JSON") from exc
    except (socket.timeout, TimeoutError) as exc:
        raise RuntimeError(f"{method} {path} timed out: {exc}") from exc
    except OSError as exc:
        raise RuntimeError(f"{method} {path} communication failed: {exc}") from exc


def _worker(worker_id, base_url, capability, args, stop_event):
    """Run one independent BMC-S worker identity inside this process."""
    module = GetModule()
    if not hasattr(module, "execute"):
        print(f"[BMC-S:{worker_id}] GetModule does not implement execute()", flush=True)
        return

    print(
        f"[BMC-S:{worker_id}] Worker started; orchestrator={base_url}; "
        "module=GetModule@2; destination=BMC-O /api/v1/health via ngrok",
        flush=True,
    )
    poll_interval = args.interval

    while not stop_event.is_set():
        cycle = time.monotonic()
        idle = False
        failed = False
        try:
            status, health = request_json(base_url, "/api/v1/health", timeout=args.timeout)
            if status != 200 or not isinstance(health, dict) or health.get("service") != "BMC-O":
                raise RuntimeError(f"GET /api/v1/health returned an invalid response (HTTP {status})")

            status, task = request_json(base_url, "/api/v1/tasks/claim", {
                "module_identification": MODULE_IDENTIFICATION,
                "module_version": MODULE_VERSION,
                "server_identification": worker_id,
            }, timeout=args.timeout)

            if status == 204:
                idle = True
                print(
                    f"[BMC-S:{worker_id}] No compatible pending task; "
                    f"next poll in {poll_interval:.1f}s.",
                    flush=True,
                )
            elif status == 200 and isinstance(task, dict):
                task_id = task.get("task_identification")
                if not isinstance(task_id, str) or not task_id:
                    raise RuntimeError("BMC-O returned a claimed task without task_identification")
                print(f"[BMC-S:{worker_id}] Claimed task {task_id}", flush=True)
                try:
                    if (task.get("module_identification") != MODULE_IDENTIFICATION
                            or task.get("module_version") != MODULE_VERSION):
                        raise ValueError("Claimed task module identification/version mismatch")
                    parameters = task.get("parameters")
                    if not capability.validate_parameters(parameters):
                        raise ValueError(
                            "Claimed task parameters do not match GetModule@2 DataValue contract; "
                            "recreate the task using the current create_task.py"
                        )
                    results = module.execute(parameters)
                    if not module.verify_results(results) or not capability.validate_results(results):
                        raise ValueError("GetModule returned results outside its DataValue contract")
                    status, saved = request_json(base_url, f"/api/v1/tasks/{task_id}/finish", {
                        "server_identification": worker_id,
                        "results": results,
                    }, timeout=args.timeout)
                    if status != 200:
                        raise RuntimeError(f"POST task finish rejected (HTTP {status}): {saved}")
                    print(
                        f"[BMC-S:{worker_id}] Task {task_id} FINISHED; "
                        f"HTTP {results['status_code']}",
                        flush=True,
                    )
                except Exception as exc:
                    try:
                        fail_status, fail_body = request_json(
                            base_url, f"/api/v1/tasks/{task_id}/fail", {
                                "server_identification": worker_id,
                                "error": f"{type(exc).__name__}: {exc}",
                            }, timeout=args.timeout
                        )
                        if fail_status != 200:
                            print(
                                f"[BMC-S:{worker_id}] Failure report rejected "
                                f"(HTTP {fail_status}): {fail_body}",
                                flush=True,
                            )
                    except Exception as report_exc:
                        print(
                            f"[BMC-S:{worker_id}] Could not report task failure: {report_exc}",
                            flush=True,
                        )
                    print(f"[BMC-S:{worker_id}] Task {task_id} FAILED: {exc}", flush=True)
                    failed = True
            else:
                raise RuntimeError(f"Claim request rejected (HTTP {status}): {task}")
        except Exception as exc:
            print(f"[BMC-S:{worker_id}] Cycle failed: {exc}", flush=True)
            failed = True

        if idle or failed:
            poll_interval = min(args.max_interval, max(args.interval, poll_interval * 2))
        else:
            poll_interval = args.interval
        elapsed = time.monotonic() - cycle
        stop_event.wait(max(0.0, poll_interval - elapsed))


def main():
    parser = argparse.ArgumentParser(description="BMC-S task workers for the bounded GetModule test")
    parser.add_argument("--orchestrator", default=DEFAULT_ORCHESTRATOR, help="BMC-O base URL")
    parser.add_argument("--interval", type=float, default=3.0,
                        help="Initial polling interval in seconds (default: 3)")
    parser.add_argument("--max-interval", type=float, default=30.0,
                        help="Maximum adaptive wait after idle cycles or errors (default: 30)")
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument("--threads", type=int, default=1,
                        help="Number of independent BMC-S worker identities (default: 1; maximum: 32)")
    parser.add_argument("--server-id", default=f"bmc-s-{uuid.uuid4()}",
                        help="Base server identity; worker suffixes are added when --threads > 1")
    parser.add_argument("--register", action="store_true",
                        help="Explicitly register this instance and report OS metadata to BMC-O")
    args = parser.parse_args()
    if (args.interval <= 0 or args.max_interval < args.interval
            or args.timeout <= 0 or not 1 <= args.threads <= 32):
        parser.error("intervals, timeout or threads is outside its valid range")

    base_url = args.orchestrator.rstrip("/")
    parsed_endpoint = urlsplit(base_url)
    if (parsed_endpoint.scheme not in ("http", "https") or not parsed_endpoint.hostname
            or parsed_endpoint.path not in ("", "/") or parsed_endpoint.query or parsed_endpoint.fragment
            or parsed_endpoint.username is not None or parsed_endpoint.password is not None):
        parser.error("--orchestrator must be a base http(s) URL without credentials, path, query or fragment")
    source = CapabilitySource(Path(__file__).resolve().parent / "src" / "modules")
    source.load()
    capability = source.get(MODULE_IDENTIFICATION)
    if capability is None or capability.module_version != MODULE_VERSION:
        raise SystemExit("Local GetModule capability/version is unavailable or incompatible")

    worker_ids = (
        [args.server_id] if args.threads == 1
        else [f"{args.server_id}-{index:02d}" for index in range(1, args.threads + 1)]
    )
    if args.register:
        for worker_id in worker_ids:
            status, registration = request_json(base_url, "/api/v1/servers/register", {
                "server_identification": worker_id,
                "os_name": platform.system(),
                "os_release": platform.release(),
            }, timeout=args.timeout)
            if status != 201:
                raise SystemExit(
                    f"Explicit registration failed for {worker_id} "
                    f"(HTTP {status}): {registration}"
                )
            print(
                f"[BMC-S] Registered {worker_id}; OS={platform.system()} "
                f"{platform.release()}; observed address will be determined by BMC-O.",
                flush=True,
            )

    stop_event = threading.Event()
    workers = [
        threading.Thread(
            target=_worker,
            name=f"bmc-s-worker-{index:02d}",
            args=(worker_id, base_url, capability, args, stop_event),
            daemon=False,
        )
        for index, worker_id in enumerate(worker_ids, start=1)
    ]

    print(
        f"[BMC-S] Starting {len(workers)} worker(s); "
        f"orchestrator={base_url}; polling={args.interval:.1f}s",
        flush=True,
    )
    for worker in workers:
        worker.start()

    try:
        while any(worker.is_alive() for worker in workers):
            for worker in workers:
                worker.join(timeout=0.5)
    except KeyboardInterrupt:
        print("\n[BMC-S] Shutdown requested; stopping workers...", flush=True)
        stop_event.set()
        for worker in workers:
            worker.join()
        print("[BMC-S] All workers stopped.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
