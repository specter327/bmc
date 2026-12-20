#!/usr/bin/env python3
"""Create GetModule test tasks in BMC-O."""
import argparse
import json
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BMC_O = "http://127.0.0.1:12221"
MODULE_IDENTIFICATION = "01a26964-892f-7be8-b532-3d64f20b6ad7"
MODULE_VERSION = 2
PARAMETERS = {
    "protocol": "HTTPS",
    "address": "unexpelled-naissant-meta.ngrok-free.dev",
    "port": 443,
    "resource": "/api/v1/health",
}


def positive_int(value):
    try:
        amount = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be an integer") from exc
    if amount < 1:
        raise argparse.ArgumentTypeError("must be greater than zero")
    return amount


def request_json(method, path, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = Request(BMC_O + path, data=data, method=method,
                      headers={"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=5) as response:
            raw = response.read(128 * 1024)
            return response.status, json.loads(raw) if raw else None
    except HTTPError as exc:
        raw = exc.read(128 * 1024)
        try:
            body = json.loads(raw) if raw else None
        except json.JSONDecodeError:
            body = None
        return exc.code, body
    except URLError as exc:
        raise RuntimeError(f"Cannot connect to BMC-O ({BMC_O}): {exc}") from exc


def main():
    parser = argparse.ArgumentParser(description="Create and list GetModule test tasks.")
    parser.add_argument("--amount", type=positive_int, default=1)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    payload = {
        "module_identification": MODULE_IDENTIFICATION,
        "module_version": MODULE_VERSION,
        "parameters": PARAMETERS,
    }
    for index in range(args.amount):
        status, created = request_json("POST", "/api/v1/tasks", payload)
        if status != 201:
            print(f"Task creation failed (HTTP {status}): {created}", file=sys.stderr)
            return 1
        if args.verbose:
            print(json.dumps(created, indent=2, ensure_ascii=False))
    status, tasks = request_json("GET", "/api/v1/tasks")
    if status != 200 or not isinstance(tasks, list):
        print(f"Task query failed (HTTP {status}): {tasks}", file=sys.stderr)
        return 1
    counts = {state: sum(task.get("status") == state for task in tasks)
              for state in ("PENDING", "EXECUTING", "FINISHED", "FAILED")}
    if args.verbose:
        print(json.dumps(tasks, indent=2, ensure_ascii=False))
    else:
        print(f"Total: {len(tasks)}")
        print(f"Pending: {counts['PENDING']}")
        print(f"Executing: {counts['EXECUTING']}")
        print(f"Finished: {counts['FINISHED']}")
        print(f"Failed: {counts['FAILED']}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)
