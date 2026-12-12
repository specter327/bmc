#!/usr/bin/env python3
"""Persistent BMC-S connectivity monitor for the fixed BMC-O test endpoint.

This process only performs GET /api/v1/health. It does not claim, receive,
or execute tasks and does not submit results.
"""
from __future__ import annotations

import argparse
import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

DEFAULT_ORCHESTRATOR = "10.202.154.93"
DEFAULT_PORT = 12221
DEFAULT_INTERVAL = 5.0
MAX_RESPONSE = 16 * 1024


def check_orchestrator(base_url: str, timeout: float) -> dict:
    url = base_url.rstrip("/") + "/api/v1/health"
    request = Request(url, method="GET", headers={"Accept": "application/json"})
    try:
        with urlopen(request, timeout=timeout) as response:
            raw = response.read(MAX_RESPONSE)
            if response.status != 200:
                raise RuntimeError(f"BMC-O health check returned HTTP {response.status}")
    except HTTPError as exc:
        raise RuntimeError(f"BMC-O health check returned HTTP {exc.code}") from exc
    except (URLError, TimeoutError, OSError) as exc:
        reason = getattr(exc, "reason", exc)
        raise RuntimeError(f"Cannot reach BMC-O at {base_url}: {reason}") from exc

    try:
        payload = json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise RuntimeError("BMC-O returned an invalid JSON health response") from exc

    if not isinstance(payload, dict):
        raise RuntimeError("BMC-O health response must be a JSON object")
    if payload.get("service") != "BMC-O" or payload.get("status") != "ok":
        raise RuntimeError(f"Unexpected BMC-O health response: {payload}")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Persistent BMC-S connectivity monitor; health checks only"
    )
    parser.add_argument(
        "--orchestrator",
        default=DEFAULT_ORCHESTRATOR,
        help=f"BMC-O IPv4 address or hostname (default: {DEFAULT_ORCHESTRATOR})",
    )
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--timeout", type=float, default=5.0)
    parser.add_argument(
        "--interval",
        type=float,
        default=DEFAULT_INTERVAL,
        help=f"Seconds between health checks (default: {DEFAULT_INTERVAL})",
    )
    args = parser.parse_args()

    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    if args.timeout <= 0:
        parser.error("--timeout must be greater than 0")
    if args.interval <= 0:
        parser.error("--interval must be greater than 0")

    base_url = f"http://{args.orchestrator}:{args.port}"
    started_at = time.monotonic()
    previous_state: str | None = None

    print(f"[BMC-S] Monitor started. Target: {base_url}", flush=True)
    print(
        f"[BMC-S] Health check interval: {args.interval:g}s; "
        "Ctrl+C to stop. Task execution is disabled.",
        flush=True,
    )

    try:
        while True:
            checked_at = time.monotonic()
            uptime = checked_at - started_at
            try:
                health = check_orchestrator(base_url, args.timeout)
                if previous_state != "online":
                    print(
                        f"[BMC-S] BMC-O ONLINE: {base_url} "
                        f"(service={health['service']}, status={health['status']})",
                        flush=True,
                    )
                else:
                    print(
                        f"[BMC-S] BMC-O healthy; monitor uptime={uptime:.0f}s",
                        flush=True,
                    )
                previous_state = "online"
            except RuntimeError as exc:
                if previous_state != "offline":
                    print(f"[BMC-S] BMC-O OFFLINE: {exc}", flush=True)
                else:
                    print(
                        f"[BMC-S] Still waiting for BMC-O; monitor uptime={uptime:.0f}s",
                        flush=True,
                    )
                previous_state = "offline"

            elapsed = time.monotonic() - checked_at
            time.sleep(max(0.0, args.interval - elapsed))
    except KeyboardInterrupt:
        uptime = time.monotonic() - started_at
        print(f"\n[BMC-S] Monitor stopped by user after {uptime:.0f}s.", flush=True)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
