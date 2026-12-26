"""Command-line lifecycle launcher for BMC-O."""
from __future__ import annotations

import argparse
import json
import os
import stat
from pathlib import Path

from TShellCore.app import AppLauncher

from src.app import create_app


DEPLOYMENT_FILENAME = "deployment.json"


def _home() -> Path:
    configured = os.environ.get("BMC_O_HOME")
    return Path(configured).expanduser() if configured else Path.home() / ".local" / "share" / "bmc-o"


def deploy() -> int:
    home = _home()
    if home.exists() and home.is_symlink():
        raise RuntimeError("BMC-O home must not be a symbolic link.")
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(home, 0o700)
    marker = home / DEPLOYMENT_FILENAME
    payload = {"product": "BMC-O", "version": "0.1.0", "schema": 1}
    temporary = home / f".{DEPLOYMENT_FILENAME}.tmp"
    temporary.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    os.chmod(temporary, stat.S_IRUSR | stat.S_IWUSR)
    os.replace(temporary, marker)
    print(f"[BMC-O] Deployment prepared: {home}")
    return 0


def retract() -> int:
    home = _home()
    marker = home / DEPLOYMENT_FILENAME
    if not marker.is_file():
        print("[BMC-O] No deployment marker found; nothing to retract.")
        return 0
    marker.unlink()
    try:
        home.rmdir()
    except OSError:
        pass
    print("[BMC-O] Deployment marker removed. Existing user data was preserved.")
    return 0


def operate() -> int:
    marker = _home() / DEPLOYMENT_FILENAME
    if not marker.is_file():
        raise RuntimeError("BMC-O is not deployed. Run: python bmc-o.py --deploy")
    app = create_app()
    print("[BMC-O] Starting application; press Ctrl+C to stop.")
    return AppLauncher.launch(app)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bmc-o.py",
        description="BMC-O orchestrator application.",
    )
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--deploy", action="store_true", help="Prepare the local BMC-O installation.")
    actions.add_argument("--operate", action="store_true", help="Start BMC-O and its ASGI API.")
    actions.add_argument("--retract", action="store_true", help="Remove the deployment marker without deleting user data.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.deploy:
            return deploy()
        if args.retract:
            return retract()
        return operate()
    except Exception as error:
        print(f"[BMC-O] {type(error).__name__}: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
