#!/usr/bin/env python3
"""BMC-S: local module discovery and bounded test-task execution."""
from __future__ import annotations

import argparse
import json
import threading
import time
import uuid
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from src.contracts import OperationParameters
from src.module_registry import ModuleRegistry

ORCHESTRATOR = "127.0.0.1"
ORCHESTRATOR_PORT = 12221
MAX_RESPONSE = 64 * 1024
PRINT_LOCK = threading.Lock()


def log(server_id: str, message: str):
    with PRINT_LOCK:
        print(f"[BMC-S:{server_id[:8]}] {message}", flush=True)


def api(method: str, path: str, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = Request(
        f"http://{ORCHESTRATOR}:{ORCHESTRATOR_PORT}{path}",
        data=data,
        method=method,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=5) as response:
            raw = response.read(MAX_RESPONSE)
            return response.status, json.loads(raw) if raw else None
    except HTTPError as exc:
        raw = exc.read(MAX_RESPONSE)
        try:
            return exc.code, json.loads(raw) if raw else None
        except json.JSONDecodeError:
            return exc.code, {"error": raw.decode("utf-8", errors="replace")}
    except URLError as exc:
        raise RuntimeError(f"Cannot reach BMC-O: {exc}") from exc


def compatible_modules(registry: ModuleRegistry, server_id: str) -> list:
    status, catalog = api("GET", "/api/v1/modules")
    if status != 200 or not isinstance(catalog, list):
        raise RuntimeError(f"Cannot read authoritative module catalog: HTTP {status}")

    authoritative = {
        item.get("module_identification"): item
        for item in catalog if isinstance(item, dict)
    }
    compatible = []
    for module in registry.list_modules():
        official = authoritative.get(module.module_identification)
        if official is None:
            continue
        local = module.describe()
        # Exact contract equality prevents a same-version but divergent local
        # implementation from being treated as compatible.
        if local == official:
            compatible.append(module)
        else:
            log(server_id, f"Incompatible local contract: {module.module_name} "
                           f"{module.module_identification}@{module.module_version}")
    return compatible


def run_once(registry: ModuleRegistry, server_id: str) -> bool:
    modules = compatible_modules(registry, server_id)
    for module in modules:
        claim = {
            "module_identification": module.module_identification,
            "module_version": module.module_version,
            "server_identification": server_id,
        }
        status, task = api("POST", "/api/v1/tasks/claim", claim)
        if status == 204:
            continue
        if status != 200:
            log(server_id, f"Claim rejected: HTTP {status}: {task}")
            continue

        task_id = task["task_identification"]
        log(server_id, f"Executing {task_id} using {module.module_name} "
                       f"{module.module_identification}@{module.module_version}")
        try:
            parameters = task.get("parameters")
            if not module.verify_parameters(parameters):
                raise ValueError("Task parameters do not satisfy the local module contract")
            results = module.execute(OperationParameters(parameters))
            if not module.verify_results(results):
                raise ValueError("Module results do not satisfy its declared contract")
            finish = {"server_identification": server_id, "results": dict(results)}
        except Exception as exc:
            finish = {"server_identification": server_id, "execution_error": str(exc)}

        finish_status, finished = api(
            "POST", f"/api/v1/tasks/{task_id}/finish", finish
        )
        log(server_id, f"Completion HTTP {finish_status}: "
                       f"{json.dumps(finished, ensure_ascii=False)}")
        return True
    return False


def worker(server_id: str, registry: ModuleRegistry, poll: float, once: bool,
           stop_event: threading.Event):
    log(server_id, f"Worker started; discovered modules: {len(registry.list_modules())}")
    while not stop_event.is_set():
        try:
            worked = run_once(registry, server_id)
        except RuntimeError as exc:
            log(server_id, str(exc))
            worked = False

        if once:
            break
        if not worked:
            stop_event.wait(poll)
    log(server_id, "Worker stopped")


def main():
    parser = argparse.ArgumentParser(description="BMC-S local test server")
    parser.add_argument("--poll", type=float, default=2.0,
                        help="poll interval in seconds")
    parser.add_argument("--once", action="store_true",
                        help="each worker claims at most one task, then exits")
    parser.add_argument("--threads", type=int, default=1,
                        help="number of concurrent BMC-S workers (default: 1)")
    args = parser.parse_args()

    if args.poll < 0.2:
        parser.error("--poll must be at least 0.2 seconds")
    if args.threads < 1:
        parser.error("--threads must be at least 1")

    registry = ModuleRegistry()
    try:
        registry.discover()
    except Exception as exc:
        raise SystemExit(f"Module discovery failed: {exc}") from exc
    if not registry.list_modules():
        raise SystemExit("No module implementations discovered in src/modules")

    stop_event = threading.Event()
    workers = []
    log("manager", f"Discovered {len(registry.list_modules())} local module(s)")
    log("manager", f"Launching {args.threads} worker(s); poll interval: {args.poll}s")

    for index in range(args.threads):
        server_id = str(uuid.uuid4())
        thread = threading.Thread(
            target=worker,
            args=(server_id, registry, args.poll, args.once, stop_event),
            name=f"BMC-S-{index + 1}",
            daemon=True,
        )
        workers.append(thread)
        thread.start()

    try:
        for thread in workers:
            thread.join()
    except KeyboardInterrupt:
        log("manager", "Shutdown requested")
        stop_event.set()
        for thread in workers:
            thread.join()


if __name__ == "__main__":
    main()
