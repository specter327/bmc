#!/usr/bin/env python3
"""Create local-fixture tasks in BMC-O and display the registered task summary."""
import argparse
import json
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BMC_O = "http://127.0.0.1:12221"
MODULE_IDENTIFICATION = "01a26964-892f-7be8-b532-3d64f20b6ad7"
MODULE_VERSION = 1
PARAMETERS = {
    "protocol": "HTTP",
    "address": "127.0.0.1",
    "port": 8080,
    "resource": "/api/v1/instance/status",
}


def positive_int(value):
    try:
        amount = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("debe ser un número entero") from exc
    if amount < 1:
        raise argparse.ArgumentTypeError("debe ser mayor que cero")
    return amount


def parse_args():
    parser = argparse.ArgumentParser(
        description="Crear tareas de prueba en BMC-O y consultar las tareas registradas."
    )
    parser.add_argument("--amount", type=positive_int, default=1,
                        help="cantidad de tareas que crear (por defecto: 1)")
    parser.add_argument("--verbose", action="store_true",
                        help="mostrar detalles de las tareas y sus resultados")
    return parser.parse_args()


def request_json(method, path, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = Request(
        BMC_O + path,
        data=data,
        method=method,
        headers={"Content-Type": "application/json"},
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
    args = parse_args()
    payload = {
        "module_identification": MODULE_IDENTIFICATION,
        "module_version": MODULE_VERSION,
        "parameters": PARAMETERS,
    }

    for index in range(args.amount):
        status, created = request_json("POST", "/api/v1/tasks", payload)
        if status != 201:
            print(f"Error creando tarea {index + 1}/{args.amount} "
                  f"(HTTP {status}): {created}", file=sys.stderr)
            return 1
        if args.verbose:
            print(f"Tarea creada ({index + 1}/{args.amount}):")
            print(json.dumps(created, indent=2, ensure_ascii=False))

    status, tasks = request_json("GET", "/api/v1/tasks")
    if status != 200 or not isinstance(tasks, list):
        print(f"Error consultando tareas (HTTP {status}): {tasks}",
              file=sys.stderr)
        return 1

    finished = sum(1 for task in tasks if task.get("status") == "FINISHED")
    pending = sum(1 for task in tasks if task.get("status") == "PENDING")
    failed = sum(1 for task in tasks if task.get("status") == "FAILED")

    if not args.verbose:
        print(f"Total de tareas: {len(tasks)}")
        print(f"Total de terminadas: {finished}")
        print(f"Total de pendientes: {pending}")
        return 0

    print(f"\nTareas registradas ({len(tasks)}):")
    for task in tasks:
        print(f"\n- ID: {task['task_identification']}")
        print(f"  Estado: {task['status']}")
        print(f"  Módulo: {task['module_identification']}@{task['module_version']}")
        print(f"  Parámetros: {json.dumps(task['parameters'], ensure_ascii=False)}")
        if task.get("results") is not None:
            print("  Resultados:")
            print(json.dumps(task["results"], indent=4, ensure_ascii=False))
        elif task.get("execution_error"):
            print(f"  Error de ejecución: {task['execution_error']}")
        else:
            print("  Resultados: todavía no disponibles")

    print("\nResumen:")
    print(f"  Total de tareas: {len(tasks)}")
    print(f"  Total de terminadas: {finished}")
    print(f"  Total de pendientes: {pending}")
    print(f"  Total de fallidas: {failed}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)
