"""BMC-O adapter for the local, authoritative CapabilitySource repository."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException

from TShellCore.services import ServiceBase, ServiceStatus

from src.capability_source import CapabilitySource


class CapabilitySourceService(ServiceBase):
    NAME = "capability-source"
    PRIORITY = 10
    REQUIRED = True
    force_autostart = True

    def __init__(self, *, app: object, kernel: object, services: object) -> None:
        super().__init__(app=app, kernel=kernel, services=services)
        repository = Path(__file__).resolve().parents[4] / "src" / "modules"
        self.source = CapabilitySource(repository)
        self._router = APIRouter(tags=["CapabilitySource"])
        self._router.add_api_route("/capabilities/modules", self.list_modules, methods=["GET"])
        self._router.add_api_route(
            "/capabilities/modules/{module_identification}",
            self.get_module,
            methods=["GET"],
        )

    @property
    def API(self) -> APIRouter:
        return self._router

    @staticmethod
    def _public_description(module: Any) -> dict[str, Any]:
        description = module.to_dict()
        description.pop("source_path", None)
        return description

    async def list_modules(self) -> list[dict[str, Any]]:
        return [self._public_description(module) for module in self.source.modules]

    async def get_module(self, module_identification: str) -> dict[str, Any]:
        module = self.source.get(module_identification)
        if module is None:
            raise HTTPException(status_code=404, detail="Module not found.")
        return self._public_description(module)

    async def start(self) -> bool:
        self.source.load()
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
            "repository": str(self.source.repository_path),
            "module_count": len(self.source.modules),
        }

    def _publish_state(self) -> None:
        self.kernel.data.publish("services", self.NAME, self.snapshot())
