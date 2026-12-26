"""BMC-O composition root built on T-Shell Core."""
from __future__ import annotations

import os

from TShellCore.app import App

from src.services.application.asgiserver.service import ASGIServerService
from src.services.application.core.service import CoreService
from src.services.application.services.service import ServicesService
from src.services.bmc_o.api import build_api
from src.services.bmc_o.capability_source.service import CapabilitySourceService
from src.services.bmc_o.knowledge_source.service import KnowledgeSourceService
from src.services.bmc_o.task_orchestrator.service import TaskOrchestratorService
from src.services.bmc_o.server_orchestrator.service import ServerOrchestratorService


class BMCApplication(App):
    """BMC-O application; T-Shell Core owns runtime and service lifecycle."""

    async def run(self, *, autostart: bool = True) -> bool:
        return await super().run(autostart=True)


def create_app(*, address: str | None = None, port: int | None = None) -> BMCApplication:
    """Compose BMC-O services and mount their routers into one ASGI server."""
    app = BMCApplication(
        name="BMC-O",
        version="0.1.0",
        description="BMC orchestrator application.",
        services=(
            CoreService,
            ServicesService,
            CapabilitySourceService,
            KnowledgeSourceService,
            TaskOrchestratorService,
            ServerOrchestratorService,
            ASGIServerService,
        ),
        interfaces=(),
    )
    server = app.services.require("asgi-server", ASGIServerService)
    server.configure(
        address=address or os.environ.get("BMC_O_HOST", "0.0.0.0"),
        port=port if port is not None else int(os.environ.get("BMC_O_PORT", "12221")),
    )
    server.mount_api(build_api(app), path="/")
    return app
