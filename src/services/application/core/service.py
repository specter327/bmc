"""Adapter exposing the T-Shell Core runtime as an application service."""
from __future__ import annotations

from TShellCore.services import ServiceBase, ServiceStatus


class CoreService(ServiceBase):
    NAME = "core"
    PRIORITY = -100
    REQUIRED = True
    force_autostart = True

    async def start(self) -> bool:
        if self.status is ServiceStatus.ACTIVE:
            return True
        self._set_status(ServiceStatus.ACTIVE)
        self.kernel.data.publish("services", self.NAME, self.snapshot())
        return True

    async def stop(self) -> bool:
        self._set_status(ServiceStatus.INACTIVE)
        self.kernel.data.publish("services", self.NAME, self.snapshot())
        return True

    def snapshot(self) -> dict[str, object]:
        return {
            "name": self.NAME,
            "status": self.status.value,
            "runtime_status": self.kernel.runtime.status.value,
            "task_count": self.kernel.tasks.count,
        }
