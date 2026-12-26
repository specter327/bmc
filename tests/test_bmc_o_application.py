"""Tests for the BMC-O application composition and lifecycle foundation."""
from __future__ import annotations

import asyncio
import json

from fastapi.testclient import TestClient

from launcher import DEPLOYMENT_FILENAME, deploy, retract
from src.app import create_app


def test_application_composes_expected_services() -> None:
    app = create_app(address="127.0.0.1", port=0)
    names = {service.name for service in app.services.list()}
    assert names == {
        "core",
        "services",
        "capability-source",
        "knowledge-source",
        "task-orchestrator",
        "server-orchestrator",
        "asgi-server",
    }


def test_api_exposes_health_catalog_and_knowledge_status() -> None:
    app = create_app(address="127.0.0.1", port=0)
    capability = app.services.require("capability-source")
    asyncio.run(capability.start())

    server = app.services.require("asgi-server")
    client = TestClient(server.application)
    assert client.get("/api/v1/health").json() == {
        "service": "BMC-O",
        "version": "0.1.0",
        "status": "ok",
    }
    modules = client.get("/api/v1/capabilities/modules").json()
    assert isinstance(modules, list)
    assert any(item["module_name"] == "HTTP GET" for item in modules)
    assert all("source_path" not in item for item in modules)

    knowledge = client.get("/api/v1/knowledge-source").json()
    assert knowledge["backend"] == "PostgreSQL"
    assert "tasks" in knowledge["implemented_persistence"]
    assert "campaigns" in knowledge["implemented_persistence"]
    assert client.get("/api/v1/tasks").status_code == 503
    assert client.get("/api/v1/campaigns").status_code == 503
    assert client.get("/api/v1/servers").status_code == 503


def test_services_platform_starts_and_stops_the_asgi_host() -> None:
    async def scenario() -> None:
        app = create_app(address="127.0.0.1", port=0)
        assert await app.services.start(autostart=True)
        server = app.services.require("asgi-server")
        assert server.is_running
        assert await app.services.stop()
        assert not server.is_running

    asyncio.run(scenario())


def test_deploy_and_retract_preserve_unmanaged_data(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("BMC_O_HOME", str(tmp_path / "bmc-o"))
    assert deploy() == 0
    home = tmp_path / "bmc-o"
    marker = home / DEPLOYMENT_FILENAME
    assert json.loads(marker.read_text(encoding="utf-8"))["product"] == "BMC-O"

    user_file = home / "operator-data.txt"
    user_file.write_text("preserve", encoding="utf-8")
    assert retract() == 0
    assert not marker.exists()
    assert user_file.read_text(encoding="utf-8") == "preserve"
