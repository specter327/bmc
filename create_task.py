#!/usr/bin/env python3
"""Create one test task in BMC-O and display all registered tasks."""
import json
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BMC_O = "http://127.0.0.1:12221"
MODULE_IDENTIFICATION = "01a26964-892f-7be8-b532-3d64f20b6ad7"
MODULE_VERSION = 1
TARGET_URL = "http://127.0.0.1:8080/api/v1/instance/status"


def request_json(method, path, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = Request(
        BMC_O + path,
        data=data,
        method=method,
        headers={"Content-Type": "application/json"}
    )
    try:
        with urlopen(request, timeout=5) as response:
            raw = response.read()
            return response.status, json.loads(raw) if raw else None
    except HTTPError as exc:
        raw = exc.read()
        try:
            body = json.loads(raw) if raw else None
        except json.JSONDecodeError:
            body = raw.decode("utf-8", errors="replace")
        return exc.code, body
    except URLError as exc:
        raise RuntimeError(f"No se pudo conectar con BMC-O ({BMC_O}): {exc}") from exc


def main():
    payload = {
        "module_identification": MODULE_IDENTIFICATION,
        "module_version": MODULE_VERSION,
        "parameters": {"url": TARGET_URL}
    }

    status, created = request_json("POST", "/api/v1/tasks", payload)
    if status != 201:
        print(f"Error creando tarea (HTTP {status}): {created}", file=sys.stderr)
        return 1

    print("Tarea creada:")
    print(json.dumps(created, indent=2, ensure_ascii=False))

    status, tasks = request_json("GET", "/api/v1/tasks")
    if status != 200:
        print(f"Error consultando tareas (HTTP {status}): {tasks}", file=sys.stderr)
        return 1

    print(f"\nTareas registradas ({len(tasks)}):")
    for task in tasks:
        print(f"\n- ID: {task['task_identification']}")
        print(f"  Estado: {task['status']}")
        print(
            f"  Módulo: "
            f"{task['module_identification']}@{task['module_version']}"
        )
        print(f"  Destino: {task['parameters'].get('url')}")

        results = task.get("results")
        if results is None:
            print("  Resultados: todavía no disponibles")
        else:
            print("  Resultados:")
            print(
                json.dumps(
                    results,
                    indent=4,
                    ensure_ascii=False
                )
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
