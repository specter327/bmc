#!/usr/bin/env python3
"""BMC-S connectivity diagnostic for the fixed BMC-O test endpoint.

This test client only performs GET /api/v1/health. It does not claim,
receive, or execute tasks and does not submit results.
"""
from __future__ import annotations

import argparse
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

DEFAULT_ORCHESTRATOR = "10.202.154.93"
DEFAULT_PORT = 12221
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
    except URLError as exc:
        raise RuntimeError(f"Cannot reach BMC-O at {base_url}: {exc.reason}") from exc
    except TimeoutError as exc:
        raise RuntimeError(f"Connection to BMC-O timed out: {base_url}") from exc

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError("BMC-O returned an invalid JSON health response") from exc

    if not isinstance(payload, dict):
        raise RuntimeError("BMC-O health response must be a JSON object")
    if payload.get("service") != "BMC-O" or payload.get("status") != "ok":
        raise RuntimeError(f"Unexpected BMC-O health response: {payload}")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(
        description="BMC-S connectivity diagnostic; health check only"
    )
    parser.add_argument(
        "--orchestrator",
        default=DEFAULT_ORCHESTRATOR,
        help=f"BMC-O IPv4 address or hostname (default: {DEFAULT_ORCHESTRATOR})",
    )
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--timeout", type=float, default=5.0)
    args = parser.parse_args()

    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    if args.timeout <= 0:
        parser.error("--timeout must be greater than 0")

    base_url = f"http://{args.orchestrator}:{args.port}"
    try:
        health = check_orchestrator(base_url, args.timeout)
    except RuntimeError as exc:
        print(f"[BMC-S] ERROR: {exc}")
        return 1

    print(f"[BMC-S] BMC-O reachable: {base_url}")
    print(f"[BMC-S] Service status: {health['status']}")
    print("[BMC-S] Diagnostic completed; no tasks were requested or executed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
