"""BMC-O task-record service.

This service validates and persists task definitions. It does not dispatch,
claim, execute, or remotely assign work.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException

from TShellCore.services import ServiceBase, ServiceStatus

from src.types import Campaign, Task
from src.services.bmc_o.capability_source.service import CapabilitySourceService
from src.services.bmc_o.knowledge_source.service import KnowledgeSourceService


class TaskOrchestratorService(ServiceBase):
    NAME = "task-orchestrator"
    PRIORITY = 30
    REQUIRED = True
    force_autostart = True

    def __init__(self, *, app: object, kernel: object, services: object) -> None:
        super().__init__(app=app, kernel=kernel, services=services)
        self._router = APIRouter(tags=["Tasks"])
        self._router.add_api_route("/tasks", self.list_tasks, methods=["GET"])
        self._router.add_api_route("/tasks/{task_id}", self.get_task, methods=["GET"])
        self._router.add_api_route("/tasks", self.create_task, methods=["POST"])
        self._router.add_api_route("/campaigns", self.list_campaigns, methods=["GET"])
        self._router.add_api_route("/campaigns/{campaign_id}", self.get_campaign, methods=["GET"])
        self._router.add_api_route("/campaigns", self.create_campaign, methods=["POST"])

    @property
    def API(self) -> APIRouter:
        return self._router

    def _knowledge(self):
        service = self.services.require("knowledge-source", KnowledgeSourceService)
        if service.source is None:
            raise HTTPException(status_code=503, detail="KnowledgeSource is not configured.")
        return service.source

    async def list_tasks(self) -> list[dict[str, Any]]:
        return self._knowledge().list_tasks()

    async def get_task(self, task_id: str) -> dict[str, Any]:
        task = self._knowledge().get_task(task_id)
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found.")
        return task

    async def create_task(self, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            module_id = payload["module_identification"]
            module_version = payload["module_version"]
            parameters = payload["operation_parameters"]
            if not isinstance(module_id, str) or type(module_version) is not int:
                raise ValueError("module identification/version is invalid")
            capability_service = self.services.require(
                "capability-source", CapabilitySourceService
            )
            module = capability_service.source.get(module_id)
            if module is None or module.module_version != module_version:
                raise ValueError("exact module identification/version is unavailable")
            if not module.validate_parameters(parameters):
                raise ValueError("operation parameters do not satisfy the module contract")
            task = Task.create(module_id, module_version, parameters)
            self._knowledge().save_task(task)
            return task.to_dict()
        except (KeyError, TypeError, ValueError) as error:
            raise HTTPException(status_code=422, detail=str(error)) from error

    async def list_campaigns(self) -> list[dict[str, Any]]:
        return self._knowledge().list_campaigns()

    async def get_campaign(self, campaign_id: str) -> dict[str, Any]:
        campaign = self._knowledge().get_campaign(campaign_id)
        if campaign is None:
            raise HTTPException(status_code=404, detail="Campaign not found.")
        return campaign

    async def create_campaign(self, payload: dict[str, Any]) -> dict[str, Any]:
        name = payload.get("name")
        description = payload.get("description", "")
        if not isinstance(name, str) or not name.strip() or not isinstance(description, str):
            raise HTTPException(status_code=422, detail="Campaign name/description is invalid.")
        campaign = Campaign.create(name, description)
        self._knowledge().save_campaign(campaign)
        return campaign.to_dict()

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
            "capabilities": ["task-records", "campaign-records"],
            "execution_dispatch": False,
        }

    def _publish_state(self) -> None:
        self.kernel.data.publish("services", self.NAME, self.snapshot())
