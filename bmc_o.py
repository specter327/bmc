#!/usr/bin/env python3
"""BMC-O: authoritative module catalog and task orchestrator.

The prototype binds to loopback and only exposes the local test fixture module.
"""
from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from src.module_registry import ModuleRegistry

HOST = "127.0.0.1"
PORT = 12221
MAX_BODY = 64 * 1024
MODULE_REGISTRY = ModuleRegistry()
MODULE_REGISTRY.discover()
TASKS: dict[str, dict] = {}
LOCK = threading.Lock()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Handler(BaseHTTPRequestHandler):
    server_version = "BMC-O/0.2"

    def log_message(self, fmt, *args):
        print(f"[BMC-O] {self.address_string()} - {fmt % args}")

    def send_json(self, status: int, data):
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        if raw:
            self.wfile.write(raw)

    def read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > MAX_BODY:
            raise ValueError("Invalid request body size")
        raw = self.rfile.read(length)
        if len(raw) != length:
            raise ValueError("Incomplete request body")
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("JSON body must be an object")
        return data

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/v1/health":
            return self.send_json(200, {
                "service": "BMC-O", "status": "ok",
                "loaded_modules": len(MODULE_REGISTRY.list_modules()),
            })
        if path == "/api/v1/modules":
            return self.send_json(200, MODULE_REGISTRY.describe())
        if path.startswith("/api/v1/modules/"):
            module_id = path.rsplit("/", 1)[-1]
            module = MODULE_REGISTRY.get_module(module_id)
            return self.send_json(200 if module else 404,
                                  module.describe() if module else {"error": "module not found"})
        if path == "/api/v1/tasks":
            with LOCK:
                return self.send_json(200, list(TASKS.values()))
        if path.startswith("/api/v1/tasks/"):
            task_id = path.rsplit("/", 1)[-1]
            with LOCK:
                task = TASKS.get(task_id)
                return self.send_json(200 if task else 404, task or {"error": "task not found"})
        return self.send_json(404, {"error": "not found"})

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            body = self.read_json()

            if path == "/api/v1/tasks":
                module_id = body.get("module_identification")
                version = body.get("module_version")
                parameters = body.get("parameters")
                module = MODULE_REGISTRY.get_module(module_id) if isinstance(module_id, str) else None
                if module is None:
                    return self.send_json(400, {"error": "unknown module"})
                if type(version) is not int or version != module.module_version:
                    return self.send_json(409, {
                        "error": "module version mismatch",
                        "required_version": module.module_version,
                    })
                if not module.verify_parameters(parameters):
                    return self.send_json(422, {"error": "parameters do not satisfy module contract"})

                now = utc_now()
                task_id = str(uuid.uuid4())
                task = {
                    "task_identification": task_id,
                    "module_identification": module.module_identification,
                    "module_version": module.module_version,
                    "status": "PENDING",
                    "parameters": parameters,
                    "results": None,
                    "execution_error": None,
                    "created_at": now,
                    "updated_at": now,
                    "assigned_to": None,
                }
                with LOCK:
                    TASKS[task_id] = task
                print(f"[BMC-O] Created task {task_id} ({module.module_name}@{module.module_version})")
                return self.send_json(201, task)

            if path == "/api/v1/tasks/claim":
                module_id = body.get("module_identification")
                version = body.get("module_version")
                server_id = body.get("server_identification")
                module = MODULE_REGISTRY.get_module(module_id) if isinstance(module_id, str) else None
                if module is None or type(version) is not int or module.module_version != version:
                    return self.send_json(409, {"error": "module unavailable or incompatible"})
                if not isinstance(server_id, str) or not server_id.strip():
                    return self.send_json(400, {"error": "server_identification required"})

                with LOCK:
                    task = next((item for item in TASKS.values()
                                 if item["status"] == "PENDING"
                                 and item["module_identification"] == module_id
                                 and item["module_version"] == version), None)
                    if task is None:
                        self.send_response(204)
                        self.end_headers()
                        return
                    task["status"] = "EXECUTING"
                    task["assigned_to"] = server_id
                    task["updated_at"] = utc_now()
                    claimed = dict(task)
                print(f"[BMC-O] Assigned task {claimed['task_identification']} to {server_id}")
                return self.send_json(200, claimed)

            if path.startswith("/api/v1/tasks/") and path.endswith("/finish"):
                task_id = path.split("/")[-2]
                with LOCK:
                    task = TASKS.get(task_id)
                    if task is None:
                        return self.send_json(404, {"error": "task not found"})
                    if (task["status"] != "EXECUTING"
                            or task["assigned_to"] != body.get("server_identification")):
                        return self.send_json(409, {"error": "task is not assigned to this server"})

                    module = MODULE_REGISTRY.get_module(task["module_identification"])
                    if module is None or module.module_version != task["module_version"]:
                        return self.send_json(409, {"error": "authoritative module definition changed"})

                    execution_error = body.get("execution_error")
                    if execution_error is not None:
                        if not isinstance(execution_error, str) or not execution_error:
                            return self.send_json(400, {"error": "execution_error must be a non-empty string"})
                        task["status"] = "FAILED"
                        task["execution_error"] = execution_error[:2048]
                    else:
                        results = body.get("results")
                        if not module.verify_results(results):
                            return self.send_json(422, {"error": "results do not satisfy module contract"})
                        task["status"] = "FINISHED"
                        task["results"] = results
                    task["updated_at"] = utc_now()
                    finished = dict(task)
                print(f"[BMC-O] Task {task_id}: {finished['status']}")
                return self.send_json(200, finished)

            return self.send_json(404, {"error": "not found"})
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            return self.send_json(400, {"error": str(exc)})
        except Exception as exc:
            return self.send_json(500, {"error": str(exc)})


if __name__ == "__main__":
    print(f"[BMC-O] Dynamically loaded modules: {len(MODULE_REGISTRY.list_modules())}")
    for definition in MODULE_REGISTRY.describe():
        print(f"[BMC-O] - {definition['module_name']} {definition['module_identification']}@{definition['module_version']}")
    print(f"[BMC-O] Listening on http://{HOST}:{PORT}")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
