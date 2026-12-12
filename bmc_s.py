#!/usr/bin/env python3
"""BMC-S monolithic prototype. Python 3.10+, standard library only."""
from __future__ import annotations

import argparse
import http.client
import json
import time
import uuid
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ORCHESTRATOR = "127.0.0.1"
ORCHESTRATOR_PORT = 12221
MODULES_FILE = Path(__file__).with_name("modules.json")
SERVER_ID = str(uuid.uuid4())
MAX_RESPONSE = 64 * 1024

# Installed implementations. An entry is executable only when its version
# exactly matches the shared module repository.
MODULE_IMPLEMENTATIONS = {
    "01a26964-892f-7be8-b532-3d64f20b6ad7": {
        "module_version": 1,
        "execute": "http_get"
    }
}
REPOSITORY = {
    item["module_identification"]: item
    for item in json.loads(MODULES_FILE.read_text(encoding="utf-8"))["modules"]
}


def api(method: str, path: str, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    request = Request(
        f"http://{ORCHESTRATOR}:{ORCHESTRATOR_PORT}{path}",
        data=data,
        method=method,
        headers={"Content-Type": "application/json"}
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
            return exc.code, {"error": raw.decode(errors="replace")}
    except URLError as exc:
        raise RuntimeError(f"Cannot reach BMC-O: {exc}") from exc


def installed_compatible_modules():
    compatible = {}
    for module_id, implementation in MODULE_IMPLEMENTATIONS.items():
        definition = REPOSITORY.get(module_id)
        if definition and definition["module_version"] == implementation["module_version"]:
            compatible[module_id] = implementation
    return compatible


def execute_http_get(parameters: dict) -> dict:
    target = parameters.get("url")
    parsed = urlparse(target or "")
    # This prototype intentionally supports only the local fixture endpoint.
    if (parsed.scheme != "http" or parsed.hostname != "127.0.0.1"
            or parsed.port != 8080 or parsed.username or parsed.password):
        raise ValueError("Only http://127.0.0.1:8080 targets are permitted")
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query
    connection = http.client.HTTPConnection("127.0.0.1", 8080, timeout=3)
    try:
        connection.request("GET", path, headers={"User-Agent": "BMC-S/0.1"})
        response = connection.getresponse()
        body = response.read(MAX_RESPONSE)
        return {
            "status_code": response.status,
            "reason": response.reason,
            "response": body.decode("utf-8", errors="replace"),
            "truncated_at_bytes": MAX_RESPONSE
        }
    finally:
        connection.close()


def run_once(compatible):
    for module_id, implementation in compatible.items():
        definition = REPOSITORY[module_id]
        claim = {
            "module_identification": module_id,
            "module_version": definition["module_version"],
            "server_identification": SERVER_ID
        }
        status, task = api("POST", "/api/v1/tasks/claim", claim)
        if status == 204:
            continue
        if status != 200:
            print(f"[BMC-S] Claim rejected: HTTP {status}: {task}")
            continue
        task_id = task["task_identification"]
        print(f"[BMC-S] Executing {task_id} using {module_id}@{definition['module_version']}")
        try:
            if implementation["execute"] == "http_get":
                results = execute_http_get(task["parameters"])
            else:
                raise RuntimeError("No implementation registered")
        except Exception as exc:
            results = {"error": str(exc)}
        finish = {"server_identification": SERVER_ID, "results": results}
        finish_status, finished = api("POST", f"/api/v1/tasks/{task_id}/finish", finish)
        print(f"[BMC-S] Completion HTTP {finish_status}: {json.dumps(finished, ensure_ascii=False)}")
        return True
    return False


def main():
    parser = argparse.ArgumentParser(description="BMC-S local test server")
    parser.add_argument("--poll", type=float, default=2.0, help="poll interval in seconds")
    parser.add_argument("--once", action="store_true", help="claim at most one task, then exit")
    args = parser.parse_args()
    if args.poll < 0.2:
        parser.error("--poll must be at least 0.2 seconds")
    compatible = installed_compatible_modules()
    print(f"[BMC-S] Server identification: {SERVER_ID}")
    print(f"[BMC-S] Compatible installed modules: {len(compatible)}")
    if not compatible:
        raise SystemExit("No compatible module implementation found in modules.json")
    while True:
        try:
            worked = run_once(compatible)
        except RuntimeError as exc:
            print(f"[BMC-S] {exc}")
            worked = False
        if args.once:
            break
        if not worked:
            time.sleep(args.poll)


if __name__ == "__main__":
    main()
