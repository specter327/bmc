"""Bounded HTTP GET capability used by the authorized tethering test.

This package's __init__.py is its public module interface and declares the
capability contract consumed by CapabilitySource.
"""
from __future__ import annotations

from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from datavalue import ComplexData, PrimitiveData
from src.module_contract import ModuleContract

TARGET_ADDRESS = "10.202.154.93"
TARGET_PORT = 8080
TARGET_RESOURCE = "/api/v1/instance/status"
REQUEST_TIMEOUT = 5.0
MAX_RESPONSE_BYTES = 64 * 1024


def _primitive(data_type, name, description, **kwargs):
    return PrimitiveData(
        data_type=data_type, value=None, name=name,
        description=description, data_class=True, **kwargs
    )


_PARAMETERS = ComplexData(
    data_type=dict, value=None, name="Get parameters",
    description="Parameters for the fixed BMC test HTTP endpoint",
    possible_values={
        "protocol": _primitive(str, "Protocol", "HTTP only", possible_values=("HTTP",)),
        "address": _primitive(str, "Address", "Fixed authorized test host", possible_values=(TARGET_ADDRESS,)),
        "port": _primitive(int, "Port", "Fixed test port", minimum_size=TARGET_PORT, maximum_size=TARGET_PORT),
        "resource": _primitive(str, "Resource", "Fixed test resource", possible_values=(TARGET_RESOURCE,)),
    },
    data_class=True,
)
_RESULTS = ComplexData(
    data_type=dict, value=None, name="Get results",
    description="HTTP status and bounded response body",
    possible_values={
        "status_code": _primitive(int, "Status code", "HTTP response status", minimum_size=100, maximum_size=599),
        "response": _primitive(str, "Response", "Response body, limited to 64 KiB"),
    },
    data_class=True,
)


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class GetModule(ModuleContract):
    CAPABILITY = {
        "module_identification": "01a26964-892f-7be8-b532-3d64f20b6ad7",
        "module_version": 1,
        "module_name": "HTTP GET",
        "module_description": "Performs a bounded HTTP GET against the fixed local test service.",
        "parameters": _PARAMETERS.to_dict(),
        "results": _RESULTS.to_dict(),
    }

    def execute(self, parameters):
        if not self.verify_parameters(parameters):
            raise ValueError("Invalid GetModule parameters")
        url = f"http://{TARGET_ADDRESS}:{TARGET_PORT}{TARGET_RESOURCE}"
        request = Request(url, method="GET", headers={"Accept": "application/json, text/plain"})
        opener = build_opener(_NoRedirect)
        try:
            with opener.open(request, timeout=REQUEST_TIMEOUT) as response:
                body = response.read(MAX_RESPONSE_BYTES + 1)
                status = response.status
        except HTTPError as exc:
            body = exc.read(MAX_RESPONSE_BYTES + 1)
            status = exc.code
        except (URLError, TimeoutError, OSError) as exc:
            raise RuntimeError(f"Test endpoint request failed: {exc}") from exc
        if len(body) > MAX_RESPONSE_BYTES:
            raise ValueError("Test endpoint response exceeds 64 KiB")
        return {"status_code": int(status), "response": body.decode("utf-8", errors="replace")}

    def verify_parameters(self, parameters):
        try:
            return bool(_PARAMETERS.validate(parameters))
        except (TypeError, ValueError):
            return False

    def verify_results(self, results):
        try:
            return bool(_RESULTS.validate(results))
        except (TypeError, ValueError):
            return False
