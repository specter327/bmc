"""BMC-O adapter exposing the currently implemented KnowledgeSource backend."""
from __future__ import annotations

from fastapi import APIRouter

from TShellCore.services import ServiceBase, ServiceStatus

from src.knowledge_source import KnowledgeSourceConfig, KnowledgeSource, KnowledgeSourceError


class KnowledgeSourceService(ServiceBase):
    NAME = "knowledge-source"
    PRIORITY = 20
    REQUIRED = True
    force_autostart = True
    FUNCTIONAL_ON_START = False

    def __init__(self, *, app: object, kernel: object, services: object) -> None:
        super().__init__(app=app, kernel=kernel, services=services)
        self._config: KnowledgeSourceConfig | None = None
        self._source: KnowledgeSource | None = None
        self._configuration_error: str | None = None
        self._router = APIRouter(tags=["KnowledgeSource"])
        self._router.add_api_route("/knowledge-source", self.status, methods=["GET"])

    @property
    def API(self) -> APIRouter:
        return self._router

    @property
    def configured(self) -> bool:
        return self._config is not None

    @property
    def source(self) -> KnowledgeSource | None:
        return self._source

    async def status(self) -> dict[str, object]:
        return self.snapshot()

    async def start(self) -> bool:
        try:
            self._config = KnowledgeSourceConfig.from_env()
            self._source = KnowledgeSource(self._config)
            self._configuration_error = None
        except KnowledgeSourceError as error:
            self._config = None
            self._source = None
            self._configuration_error = str(error)
        self._set_status(ServiceStatus.ACTIVE)
        self._publish_state()
        return True

    async def stop(self) -> bool:
        self._source = None
        self._config = None
        self._set_status(ServiceStatus.INACTIVE)
        self._publish_state()
        return True

    def snapshot(self) -> dict[str, object]:
        return {
            "name": self.NAME,
            "status": self.status.value,
            "configured": self.configured,
            "backend": "PostgreSQL",
            "implemented_persistence": [
                "entity_profiles", "audit_events", "tasks", "campaigns"
            ],
            "not_yet_persisted": ["task_execution_results", "task_progress"],
            "configuration_error": self._configuration_error,
        }

    def _publish_state(self) -> None:
        self.kernel.data.publish("services", self.NAME, self.snapshot())
