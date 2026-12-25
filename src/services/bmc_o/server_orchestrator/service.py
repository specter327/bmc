"""BMC-O server inventory query service.

The service exposes only profiles explicitly persisted in KnowledgeSource.
It does not discover, contact, or issue commands to remote BMC-S instances.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException

from TShellCore.services import ServiceBase, ServiceStatus

from src.services.bmc_o.knowledge_source.service import KnowledgeSourceService


class ServerOrchestratorService(ServiceBase):
    NAME = "server-orchestrator"
    PRIORITY = 40
    REQUIRED = True
    force_autostart = True

    def __init__(self, *, app: object, kernel: object, services: object) -> None:
        super().__init__(app=app, kernel=kernel, services=services)
        self._router = APIRouter(tags=["Servers"])
        self._router.add_api_route("/servers", self.list_servers, methods=["GET"])
        self._router.add_api_route("/servers/{server_id}", self.get_server, methods=["GET"])

    @property
    def API(self) -> APIRouter:
        return self._router

    def _knowledge(self):
        service = self.services.require("knowledge-source", KnowledgeSourceService)
        if service.source is None:
            raise HTTPException(status_code=503, detail="KnowledgeSource is not configured.")
        return service.source

    async def list_servers(self) -> list[dict[str, Any]]:
        return self._knowledge().list_entity_profiles(role="SERVER")

    async def get_server(self, server_id: str) -> dict[str, Any]:
        for server in self._knowledge().list_entity_profiles(role="SERVER"):
            if server["entity_id"] == server_id:
                return server
        raise HTTPException(status_code=404, detail="Server not found.")

    async def start(self) -> bool:
        self._set_status(ServiceStatus.ACTIVE)
        self._publish_state()
        return True

    async def stop(self) -> bool:
        self._set_status(ServiceStatus.INACTIVE)
        self._publish_state()
        return True

    def snapshot(self) -> dict[str, object]:
        return {
            "name": self.NAME,
            "status": self.status.value,
            "inventory_source": "KnowledgeSource",
            "remote_discovery": False,
            "remote_command_dispatch": False,
        }

    def _publish_state(self) -> None:
        self.kernel.data.publish("services", self.NAME, self.snapshot())
