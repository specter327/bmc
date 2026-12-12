#!/usr/bin/env python3
"""Persistent BMC-S worker: claims compatible tasks and executes local modules."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
import uuid
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from src.capability_source import CapabilitySource
from src.modules.get import GetModule

DEFAULT_ORCHESTRATOR = "10.202.154.93"
DEFAULT_PORT = 12221
MODULE_IDENTIFICATION = "01a26964-892f-7be8-b532-3d64f20b6ad7"
MODULE_VERSION = 1
MAX_RESPONSE = 96 * 1024


def request_json(base_url, path, payload=None, timeout=10):
    method = "POST" if payload is not None else "GET"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = Request(base_url.rstrip("/") + path, data=data, method=method,
                      headers={"Accept": "application/json", "Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=timeout) as response:
            raw = response.read(MAX_RESPONSE + 1)
            if len(raw) > MAX_RESPONSE:
                raise RuntimeError(f"{method} {path}: response exceeds configured limit")
            if not raw:
                return response.status, None
            try:
                return response.status, json.loads(raw)
            except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                raise RuntimeError(f"{method} {path}: BMC-O returned invalid JSON") from exc
    except HTTPError as exc:
        raw = exc.read(MAX_RESPONSE + 1)
        try:
            body = json.loads(raw) if raw else None
        except (json.JSONDecodeError, UnicodeDecodeError):
            body = None
        return exc.code, body
    except (URLError, TimeoutError, OSError) as exc:
        reason = getattr(exc, "reason", exc)
        raise RuntimeError(f"{method} {path} timed out or failed: {reason}") from exc


def main():
    parser = argparse.ArgumentParser(description="BMC-S persistent task worker for GetModule test")
    parser.add_argument("--orchestrator", default=DEFAULT_ORCHESTRATOR)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--interval", type=float, default=3.0)
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument("--server-id", default=f"bmc-s-{uuid.uuid4()}")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535 or args.interval <= 0 or args.timeout <= 0:
        parser.error("port, interval or timeout is outside its valid range")

    base_url = f"http://{args.orchestrator}:{args.port}"
    source = CapabilitySource(Path(__file__).resolve().parent / "src" / "modules")
    source.load()
    capability = source.get(MODULE_IDENTIFICATION)
    if capability is None or capability.module_version != MODULE_VERSION:
        raise SystemExit("Local GetModule capability/version is unavailable or incompatible")
    module = GetModule()
    if not hasattr(module, "execute"):
        raise SystemExit("GetModule does not implement execute()")

    print(f"[BMC-S] Worker started as {args.server_id}; orchestrator={base_url}", flush=True)
    print("[BMC-S] Enabled module: GetModule@1; fixed destination 10.202.154.93:8080", flush=True)
    try:
        while True:
            cycle = time.monotonic()
            try:
                status, health = request_json(base_url, "/api/v1/health", timeout=args.timeout)
                if status != 200 or not isinstance(health, dict) or health.get("service") != "BMC-O":
                    raise RuntimeError(f"GET /api/v1/health returned an invalid response (HTTP {status})")

                status, task = request_json(base_url, "/api/v1/tasks/claim", {
                    "module_identification": MODULE_IDENTIFICATION,
                    "module_version": MODULE_VERSION,
                    "server_identification": args.server_id,
                }, timeout=args.timeout)

                if status == 204:
                    print("[BMC-S] No compatible pending task.", flush=True)
                elif status == 200 and isinstance(task, dict):
                    task_id = task.get("task_identification")
                    if not isinstance(task_id, str) or not task_id:
                        raise RuntimeError("BMC-O returned a claimed task without task_identification")
                    print(f"[BMC-S] Claimed task {task_id}", flush=True)
                    try:
                        if (task.get("module_identification") != MODULE_IDENTIFICATION
                                or task.get("module_version") != MODULE_VERSION):
                            raise ValueError("Claimed task module identification/version mismatch")
                        parameters = task.get("parameters")
                        if not capability.validate_parameters(parameters):
                            raise ValueError(
                                "Claimed task parameters do not match GetModule@1 DataValue contract; "
                                "recreate the task using the current create_task.py"
                            )
                        results = module.execute(parameters)
                        if not module.verify_results(results) or not capability.validate_results(results):
                            raise ValueError("GetModule returned results outside its DataValue contract")
                        status, saved = request_json(base_url, f"/api/v1/tasks/{task_id}/finish", {
                            "server_identification": args.server_id,
                            "results": results,
                        }, timeout=args.timeout)
                        if status != 200:
                            raise RuntimeError(f"POST task finish rejected (HTTP {status}): {saved}")
                        print(f"[BMC-S] Task {task_id} FINISHED; HTTP {results['status_code']}", flush=True)
                    except Exception as exc:
                        try:
                            fail_status, fail_body = request_json(
                                base_url, f"/api/v1/tasks/{task_id}/fail", {
                                    "server_identification": args.server_id,
                                    "error": f"{type(exc).__name__}: {exc}",
                                }, timeout=args.timeout
                            )
                            if fail_status != 200:
                                print(
                                    f"[BMC-S] Failure report rejected (HTTP {fail_status}): {fail_body}",
                                    flush=True
                                )
                        except Exception as report_exc:
                            print(f"[BMC-S] Could not report task failure: {report_exc}", flush=True)
                        print(f"[BMC-S] Task {task_id} FAILED: {exc}", flush=True)
                else:
                    print(f"[BMC-S] Claim request rejected (HTTP {status}): {task}", flush=True)
            except Exception as exc:
                print(f"[BMC-S] Cycle failed: {exc}", flush=True)
            time.sleep(max(0.0, args.interval - (time.monotonic() - cycle)))
    except KeyboardInterrupt:
        print("\n[BMC-S] Worker stopped by user.", flush=True)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
