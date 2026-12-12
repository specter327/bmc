#!/usr/bin/env python3
"""BMC-O task orchestrator. It validates, queues and atomically assigns tasks."""
from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from src.capability_source import CapabilitySource, CapabilitySourceError

HOST = "0.0.0.0"
PORT = 12221
MODULE_PATH = Path(__file__).parent / "src" / "modules"
MAX_BODY = 64 * 1024
MAX_RESULT = 80 * 1024

CAPABILITIES = CapabilitySource(MODULE_PATH)
CAPABILITIES.load()
TASKS: dict[str, dict] = {}
LOCK = threading.Lock()


def utc_now():
    return datetime.now(timezone.utc).isoformat()


class Handler(BaseHTTPRequestHandler):
    server_version = "BMC-O/0.2"

    def log_message(self, fmt, *args):
        print(f"[BMC-O] {self.address_string()} - {fmt % args}")

    def send_json(self, status, data):
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def send_empty(self, status):
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def read_json(self, limit=MAX_BODY):
        raw_length = self.headers.get("Content-Length", "")
        if not raw_length.isdigit():
            raise ValueError("Content-Length is required")
        length = int(raw_length)
        if length < 1 or length > limit:
            raise ValueError("Invalid request body size")
        value = json.loads(self.rfile.read(length))
        if not isinstance(value, dict):
            raise ValueError("JSON body must be an object")
        return value

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/v1/health":
            return self.send_json(200, {"service": "BMC-O", "status": "ok"})
        if path == "/api/v1/modules":
            return self.send_json(200, [m.to_dict() for m in CAPABILITIES.modules])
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
            if path == "/api/v1/tasks":
                body = self.read_json()
                module_id = body.get("module_identification")
                version = body.get("module_version")
                parameters = body.get("parameters")
                capability = CAPABILITIES.get(module_id) if isinstance(module_id, str) else None
                if capability is None:
                    return self.send_json(400, {"error": "unknown module"})
                if type(version) is not int or version != capability.module_version:
                    return self.send_json(409, {"error": "module version mismatch",
                                                "required_version": capability.module_version})
                if not capability.validate_parameters(parameters):
                    return self.send_json(400, {"error": "parameters do not satisfy the module DataValue contract"})
                task_id = str(uuid.uuid4())
                now = utc_now()
                task = {
                    "task_identification": task_id,
                    "module_identification": module_id,
                    "module_version": version,
                    "status": "PENDING",
                    "parameters": parameters,
                    "results": None,
                    "error": None,
                    "created_at": now,
                    "updated_at": now,
                    "assigned_to": None,
                }
                with LOCK:
                    TASKS[task_id] = task
                print(f"[BMC-O] Registered task {task_id} ({module_id}@{version})")
                return self.send_json(201, task)

            if path == "/api/v1/tasks/claim":
                body = self.read_json()
                module_id = body.get("module_identification")
                version = body.get("module_version")
                server_id = body.get("server_identification")
                capability = CAPABILITIES.get(module_id) if isinstance(module_id, str) else None
                if (capability is None or type(version) is not int
                        or capability.module_version != version):
                    return self.send_json(409, {"error": "module unavailable or incompatible"})
                if not isinstance(server_id, str) or not server_id.strip():
                    return self.send_json(400, {"error": "server_identification required"})
                with LOCK:
                    task = next((item for item in TASKS.values()
                                 if item["status"] == "PENDING"
                                 and item["module_identification"] == module_id
                                 and item["module_version"] == version), None)
                    if task is None:
                        return self.send_empty(204)
                    task["status"] = "EXECUTING"
                    task["assigned_to"] = server_id
                    task["updated_at"] = utc_now()
                    claimed = dict(task)
                print(f"[BMC-O] Assigned {claimed['task_identification']} to {server_id}")
                return self.send_json(200, claimed)

            if path.startswith("/api/v1/tasks/") and path.endswith("/finish"):
                body = self.read_json(MAX_RESULT)
                task_id = path.split("/")[-2]
                with LOCK:
                    task = TASKS.get(task_id)
                    if task is None:
                        return self.send_json(404, {"error": "task not found"})
                    if task["status"] != "EXECUTING" or task["assigned_to"] != body.get("server_identification"):
                        return self.send_json(409, {"error": "task is not assigned to this server"})
                    capability = CAPABILITIES.get(task["module_identification"])
                    results = body.get("results")
                    if capability is None or not capability.validate_results(results):
                        return self.send_json(400, {"error": "results do not satisfy the module DataValue contract"})
                    task["status"] = "FINISHED"
                    task["results"] = results
                    task["updated_at"] = utc_now()
                    finished = dict(task)
                print(f"[BMC-O] Recorded completion for {task_id}")
                return self.send_json(200, finished)

            if path.startswith("/api/v1/tasks/") and path.endswith("/fail"):
                body = self.read_json()
                task_id = path.split("/")[-2]
                error = body.get("error")
                if not isinstance(error, str):
                    return self.send_json(400, {"error": "error description required"})
                with LOCK:
                    task = TASKS.get(task_id)
                    if task is None:
                        return self.send_json(404, {"error": "task not found"})
                    if task["status"] != "EXECUTING" or task["assigned_to"] != body.get("server_identification"):
                        return self.send_json(409, {"error": "task is not assigned to this server"})
                    task["status"] = "FAILED"
                    task["error"] = error[:2000]
                    task["updated_at"] = utc_now()
                    failed = dict(task)
                print(f"[BMC-O] Recorded failure for {task_id}")
                return self.send_json(200, failed)

            return self.send_json(404, {"error": "not found"})
        except (ValueError, json.JSONDecodeError) as exc:
            return self.send_json(400, {"error": str(exc)})
        except CapabilitySourceError as exc:
            return self.send_json(500, {"error": f"capability catalog error: {exc}"})
        except Exception as exc:
            return self.send_json(500, {"error": str(exc)})


if __name__ == "__main__":
    print(f"[BMC-O] Authoritative capabilities loaded: {len(CAPABILITIES.modules)}")
    print(f"[BMC-O] Listening on http://{HOST}:{PORT}")
    print("[BMC-O] Orchestration only: no module execution occurs in this process.")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
