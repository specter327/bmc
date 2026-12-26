"""Single ASGI host for all BMC-O service routers."""
from __future__ import annotations

import asyncio

import uvicorn
from fastapi import APIRouter, FastAPI

from TShellCore.services import ServiceBase, ServiceStatus


class ASGIServerService(ServiceBase):
    NAME = "asgi-server"
    PRIORITY = 100
    REQUIRED = True
    force_autostart = True

    def __init__(self, *, app: object, kernel: object, services: object) -> None:
        super().__init__(app=app, kernel=kernel, services=services)
        self._address = "0.0.0.0"
        self._port = 12221
        self._application = FastAPI(title="BMC-O API", version="0.1.0")
        self._server: uvicorn.Server | None = None
        self._task: asyncio.Task[None] | None = None
        self._mounted: set[str] = set()

    @property
    def application(self) -> FastAPI:
        return self._application

    @property
    def address(self) -> str:
        return self._address

    @property
    def port(self) -> int:
        return self._port

    @property
    def is_running(self) -> bool:
        return bool(self._server and self._server.started and self._task and not self._task.done())

    def configure(self, address: str, port: int) -> None:
        if self.is_running:
            raise RuntimeError("ASGIServer cannot be configured while running.")
        if not isinstance(address, str) or not address.strip():
            raise ValueError("ASGI bind address must be non-empty.")
        if type(port) is not int or not 0 <= port <= 65535:
            raise ValueError("ASGI port must be an integer between 0 and 65535.")
        self._address = address.strip()
        self._port = port

    def mount_api(self, router: APIRouter, *, path: str) -> None:
        if self.is_running:
            raise RuntimeError("API routers must be mounted before ASGIServer starts.")
        if not isinstance(router, APIRouter):
            raise TypeError("router must be a FastAPI APIRouter.")
        prefix = path.rstrip("/")
        if path not in ("", "/") and not prefix.startswith("/"):
            raise ValueError(f"Invalid API prefix: {path!r}")
        if prefix in self._mounted:
            raise ValueError(f"Duplicate API prefix: {path!r}")
        self._application.include_router(router, prefix=prefix)
        self._mounted.add(prefix)

    async def start(self) -> bool:
        if self.is_running:
            return True
        config = uvicorn.Config(
            self._application,
            host=self._address,
            port=self._port,
            log_config=None,
            access_log=False,
            lifespan="on",
        )
        server = uvicorn.Server(config)
        # The application launcher owns SIGINT/SIGTERM handling.
        server.install_signal_handlers = lambda: None
        task = asyncio.create_task(server.serve(), name="bmc-o-asgi-server")
        self._server, self._task = server, task
        deadline = asyncio.get_running_loop().time() + 15.0
        try:
            while not server.started:
                if task.done():
                    await task
                    raise RuntimeError("Uvicorn exited before startup completed.")
                if asyncio.get_running_loop().time() >= deadline:
                    server.should_exit = True
                    await task
                    raise TimeoutError("Timed out waiting for ASGI server startup.")
                await asyncio.sleep(0.02)
        except BaseException:
            server.should_exit = True
            if not task.done():
                await asyncio.gather(task, return_exceptions=True)
            self._server = None
            self._task = None
            raise
        self._set_status(ServiceStatus.ACTIVE)
        self._publish_state()
        return True

    async def stop(self) -> bool:
        server, task = self._server, self._task
        if server is None or task is None:
            self._set_status(ServiceStatus.INACTIVE)
            return True
        self._set_status(ServiceStatus.STOPPING)
        server.should_exit = True
        try:
            await task
        finally:
            self._server = None
            self._task = None
        self._set_status(ServiceStatus.INACTIVE)
        self._publish_state()
        return True

    def _publish_state(self) -> None:
        self.kernel.data.publish("services", self.NAME, {
            "name": self.NAME,
            "status": self.status.value,
            "address": self._address,
            "port": self._port,
            "is_running": self.is_running,
            "mounted_apis": sorted(self._mounted),
        })
