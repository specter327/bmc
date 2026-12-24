"""Service inventory adapter backed by T-Shell ServicesPlatform."""
from __future__ import annotations

from fastapi import APIRouter

from TShellCore.services import ServiceBase, ServiceStatus


class ServicesService(ServiceBase):
    NAME = "services"
    PRIORITY = -90
    REQUIRED = True
    force_autostart = True

    def __init__(self, *, app: object, kernel: object, services: object) -> None:
        super().__init__(app=app, kernel=kernel, services=services)
        self._router = APIRouter(tags=["Application"])
        self._router.add_api_route("/services", self.status, methods=["GET"])

    @property
    def API(self) -> APIRouter:
        return self._router

    async def status(self) -> dict[str, object]:
        return {"items": self.snapshot()}

    async def start(self) -> bool:
        self._set_status(ServiceStatus.ACTIVE)
        self._publish()
        return True

    async def stop(self) -> bool:
        self._set_status(ServiceStatus.INACTIVE)
        self._publish()
        return True

    def snapshot(self) -> tuple[dict[str, object], ...]:
        return self.services.snapshot()

    def _publish(self) -> None:
        self.kernel.data.publish("services", self.NAME, {
            "name": self.NAME,
            "status": self.status.value,
            "services": self.snapshot(),
        })
