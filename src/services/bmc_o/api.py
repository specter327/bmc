"""HTTP API composition for BMC-O."""
from __future__ import annotations

from fastapi import APIRouter

from src.services.application.services.service import ServicesService
from src.services.bmc_o.capability_source.service import CapabilitySourceService
from src.services.bmc_o.knowledge_source.service import KnowledgeSourceService
from src.services.bmc_o.task_orchestrator.service import TaskOrchestratorService
from src.services.bmc_o.server_orchestrator.service import ServerOrchestratorService


def build_api(app: object) -> APIRouter:
    """Compose service-owned routers under the common versioned API prefix."""
    router = APIRouter(prefix="/api/v1", tags=["BMC-O"])
    router.include_router(app.services.require("services", ServicesService).API)
    router.include_router(app.services.require("capability-source", CapabilitySourceService).API)
    router.include_router(app.services.require("knowledge-source", KnowledgeSourceService).API)
    router.include_router(app.services.require("task-orchestrator", TaskOrchestratorService).API)
    router.include_router(app.services.require("server-orchestrator", ServerOrchestratorService).API)

    @router.get("/health")
    async def health_status() -> dict[str, str]:
        return {"service": "BMC-O", "version": "0.1.0", "status": "ok"}

    return router
