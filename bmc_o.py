#!/usr/bin/env python3
"""BMC-O task orchestrator with a loopback-only administrative API."""
from __future__ import annotations

import hmac
import ipaddress
import json
import os
import secrets
import threading
import time
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, urlencode, urlparse
from urllib.request import Request, urlopen

from src.capability_source import CapabilitySource, CapabilitySourceError

HOST = "0.0.0.0"
PORT = 12221
MODULE_PATH = Path(__file__).parent / "src" / "modules"
MAX_BODY = 64 * 1024
MAX_RESULT = 80 * 1024
SESSION_TIMEOUT_SECONDS = 45
ADMIN_TOKEN_DIRECTORY = Path("/tmp") / f"bmc-o-admin-{os.getuid()}"
ADMIN_TOKEN_PATH = ADMIN_TOKEN_DIRECTORY / "admin.token"

CAPABILITIES = CapabilitySource(MODULE_PATH)
CAPABILITIES.load()
TASKS: dict[str, dict] = {}
SERVERS: dict[str, dict] = {}
LOCK = threading.Lock()
ADMIN_TOKEN = ""
IPINFO_TOKEN = ""


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def create_admin_token():
    """Create a process-lifetime token in a user-private runtime directory."""
    ADMIN_TOKEN_DIRECTORY.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(ADMIN_TOKEN_DIRECTORY, 0o700)
    token = secrets.token_urlsafe(32)
    descriptor = os.open(
        ADMIN_TOKEN_PATH,
        os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
        0o600,
    )
    with os.fdopen(descriptor, "w", encoding="ascii") as stream:
        stream.write(token)
    os.chmod(ADMIN_TOKEN_PATH, 0o600)
    return token


def remove_admin_token():
    """Remove the runtime token only if this process still owns its value."""
    try:
        current = ADMIN_TOKEN_PATH.read_text(encoding="ascii")
        if ADMIN_TOKEN and hmac.compare_digest(current, ADMIN_TOKEN):
            ADMIN_TOKEN_PATH.unlink(missing_ok=True)
    except OSError:
        pass


def is_loopback(address):
    try:
        return ipaddress.ip_address(address.split("%", 1)[0]).is_loopback
    except ValueError:
        return False


def configure_geoip():
    """Configure the optional IPinfo Lite lookup using an operator-provided token."""
    global IPINFO_TOKEN
    IPINFO_TOKEN = os.environ.get("BMC_IPINFO_TOKEN", "").strip()
    if IPINFO_TOKEN:
        print("[BMC-O] IPinfo Lite country lookup enabled.")
    else:
        print(
            "[BMC-O] IP geolocation disabled; set BMC_IPINFO_TOKEN to enable IPinfo Lite. "
            "Registration and orchestration continue."
        )


def observed_client_ip(handler):
    """Resolve the peer IP, honoring X-Forwarded-For only from configured proxies."""
    peer_text = handler.client_address[0]
    try:
        peer = ipaddress.ip_address(peer_text)
    except ValueError:
        return peer_text
    trusted = []
    for item in os.environ.get("BMC_TRUSTED_PROXIES", "").split(","):
        item = item.strip()
        if not item:
            continue
        try:
            trusted.append(ipaddress.ip_network(item, strict=False))
        except ValueError:
            print(f"[BMC-O] Ignoring invalid trusted proxy network: {item}")
    if not any(peer in network for network in trusted):
        return str(peer)
    forwarded = handler.headers.get("X-Forwarded-For", "")
    candidates = []
    for value in forwarded.split(","):
        try:
            candidates.append(ipaddress.ip_address(value.strip()))
        except ValueError:
            continue
    # Proxies append their observed peer to X-Forwarded-For. Walk from the
    # nearest proxy toward the client and select the first untrusted address.
    for candidate in reversed(candidates):
        if not any(candidate in network for network in trusted):
            return str(candidate)
    return str(peer)


def country_for_ip(address):
    """Resolve country through IPinfo Lite; failures never block registration."""
    if not IPINFO_TOKEN:
        return None, None, None
    try:
        parsed = ipaddress.ip_address(address)
        if not parsed.is_global:
            return None, None, None
        query = urlencode({"token": IPINFO_TOKEN})
        url = f"https://api.ipinfo.io/lite/{quote(str(parsed), safe=':')}?{query}"
        request = Request(url, headers={"Accept": "application/json"}, method="GET")
        with urlopen(request, timeout=3) as response:
            raw = response.read(16 * 1024 + 1)
        if len(raw) > 16 * 1024:
            raise ValueError("IPinfo response exceeds 16 KiB")
        result = json.loads(raw.decode("utf-8"))
        if not isinstance(result, dict):
            raise ValueError("IPinfo response must be a JSON object")
        code = result.get("country_code")
        name = result.get("country")
        if not isinstance(code, str) or len(code) != 2 or not code.isalpha() or not code.isupper():
            return None, None, None
        if not isinstance(name, str) or not name.strip():
            return None, None, None
        flag = "".join(chr(0x1F1E6 + ord(char) - ord("A")) for char in code)
        return code, name, flag
    except Exception as exc:
        print(f"[BMC-O] IPinfo country lookup failed for {address} ({type(exc).__name__}).")
        return None, None, None


class Handler(BaseHTTPRequestHandler):
    server_version = "BMC-O/0.3"

    def log_message(self, fmt, *args):
        print(f"[BMC-O] {self.address_string()} - {fmt % args}")

    def send_json(self, status, data):
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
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

    def authorize_admin(self):
        # Administrative access is restricted to local callers and the
        # ephemeral token generated by this BMC-O process.
        if not is_loopback(self.client_address[0]):
            self.send_json(403, {"error": "administrative API is local-only"})
            return False
        supplied = self.headers.get("Authorization", "")
        scheme, separator, token = supplied.partition(" ")
        if (not separator or scheme.lower() != "bearer" or not ADMIN_TOKEN
                or not hmac.compare_digest(token, ADMIN_TOKEN)):
            self.send_json(401, {"error": "administrative authorization required"})
            return False
        return True

    def admin_overview(self):
        now = time.time()
        with LOCK:
            servers = []
            for server_id, item in SERVERS.items():
                active = now - item["_last_seen_epoch"] <= SESSION_TIMEOUT_SECONDS
                servers.append({
                    "server_identification": server_id,
                    "first_seen": item["first_seen"],
                    "last_seen": item["last_seen"],
                    "session_active": active,
                    "observed_ip": item.get("observed_ip"),
                    "os_name": item.get("os_name"),
                    "os_release": item.get("os_release"),
                    "country_code": item.get("country_code"),
                    "country_name": item.get("country_name"),
                    "country_flag": item.get("country_flag"),
                    "registered_at": item.get("registered_at"),
                })
            tasks = [dict(item) for item in TASKS.values()]

        counts = {
            state: sum(task.get("status") == state for task in tasks)
            for state in ("PENDING", "EXECUTING", "FINISHED", "FAILED")
        }
        servers.sort(key=lambda item: item["server_identification"])
        return {
            "generated_at": utc_now(),
            "session_timeout_seconds": SESSION_TIMEOUT_SECONDS,
            "servers": {
                "registered": len(servers),
                "available": sum(item["session_active"] for item in servers),
                "items": servers,
            },
            "tasks": {
                "total": len(tasks),
                "pending": counts["PENDING"],
                "executing": counts["EXECUTING"],
                "finished": counts["FINISHED"],
                "failed": counts["FAILED"],
                "items": tasks,
            },
        }

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/v1/health":
            return self.send_json(200, {"service": "BMC-O", "status": "ok"})
        if path == "/api/v1/modules":
            return self.send_json(200, [m.to_dict() for m in CAPABILITIES.modules])
        if path == "/api/v1/tasks":
            with LOCK:
                return self.send_json(200, list(TASKS.values()))
        if path == "/api/v1/admin/overview":
            if not self.authorize_admin():
                return
            return self.send_json(200, self.admin_overview())
        if path.startswith("/api/v1/tasks/"):
            task_id = path.rsplit("/", 1)[-1]
            with LOCK:
                task = TASKS.get(task_id)
                return self.send_json(200 if task else 404, task or {"error": "task not found"})
        return self.send_json(404, {"error": "not found"})

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            if path == "/api/v1/servers/register":
                body = self.read_json()
                server_id = body.get("server_identification")
                os_name = body.get("os_name")
                os_release = body.get("os_release")
                if not isinstance(server_id, str) or not server_id.strip():
                    return self.send_json(400, {"error": "server_identification required"})
                if not isinstance(os_name, str) or not os_name.strip() or len(os_name) > 100:
                    return self.send_json(400, {"error": "valid os_name required"})
                if not isinstance(os_release, str) or not os_release.strip() or len(os_release) > 150:
                    return self.send_json(400, {"error": "valid os_release required"})
                server_id = server_id.strip()[:200]
                observed_ip = observed_client_ip(self)
                country_code, country_name, country_flag = country_for_ip(observed_ip)
                now = utc_now()
                with LOCK:
                    previous = SERVERS.get(server_id, {})
                    SERVERS[server_id] = {
                        **previous,
                        "first_seen": previous.get("first_seen", now),
                        "last_seen": previous.get("last_seen", now),
                        "_last_seen_epoch": previous.get("_last_seen_epoch", time.time()),
                        "observed_ip": observed_ip,
                        "os_name": os_name.strip(),
                        "os_release": os_release.strip(),
                        "country_code": country_code,
                        "country_name": country_name,
                        "country_flag": country_flag,
                        "registered_at": now,
                    }
                print(f"[BMC-O] Explicit registration received from {server_id} ({observed_ip})")
                return self.send_json(201, {
                    "server_identification": server_id,
                    "registered_at": now,
                    "observed_ip": observed_ip,
                    "country_code": country_code,
                })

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
                if not isinstance(server_id, str) or not server_id.strip():
                    return self.send_json(400, {"error": "server_identification required"})
                server_id = server_id.strip()[:200]
                now_epoch = time.time()
                now_text = utc_now()
                with LOCK:
                    previous = SERVERS.get(server_id)
                    SERVERS[server_id] = {
                        **(previous or {}),
                        "first_seen": previous["first_seen"] if previous else now_text,
                        "last_seen": now_text,
                        "_last_seen_epoch": now_epoch,
                    }

                capability = CAPABILITIES.get(module_id) if isinstance(module_id, str) else None
                if (capability is None or type(version) is not int
                        or capability.module_version != version):
                    return self.send_json(409, {"error": "module unavailable or incompatible"})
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
    configure_geoip()
    ADMIN_TOKEN = create_admin_token()
    print(f"[BMC-O] Authoritative capabilities loaded: {len(CAPABILITIES.modules)}")
    print(f"[BMC-O] Listening on http://{HOST}:{PORT}")
    print("[BMC-O] Administrative API: loopback-only, ephemeral process token enabled.")
    print("[BMC-O] Orchestration only: no module execution occurs in this process.")
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[BMC-O] Shutdown requested.")
    finally:
        server.shutdown()
        server.server_close()
        remove_admin_token()
