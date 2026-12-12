"""Bounded HTTP GET module for the local BMC integration fixture."""

import http.client

from datavalue import ComplexData, PrimitiveData
from ..contracts import ModuleContract, OperationParameters, OperationResults

MAX_RESPONSE_BYTES = 64 * 1024


class GetModule(ModuleContract):
    MODULE_IDENTIFICATION = "01a26964-892f-7be8-b532-3d64f20b6ad7"
    MODULE_VERSION = 1

    @property
    def module_identification(self) -> str:
        return self.MODULE_IDENTIFICATION

    @property
    def module_version(self) -> int:
        return self.MODULE_VERSION

    @property
    def module_name(self) -> str:
        return "HTTP GET"

    @property
    def module_description(self) -> str:
        return "Performs an HTTP GET against the local BMC test service."

    @property
    def parameters_schema(self) -> ComplexData:
        return ComplexData(
            data_type=dict,
            value=None,
            name="Parameters",
            description="HTTP GET operation parameters",
            possible_values={
                "protocol": PrimitiveData(
                    str, None, name="Protocol",
                    description="Application protocol",
                    possible_values=("HTTP",), data_class=True
                ),
                "address": PrimitiveData(
                    str, None, name="Address",
                    description="Local test service address",
                    possible_values=("127.0.0.1",), data_class=True
                ),
                "port": PrimitiveData(
                    int, None, name="Port",
                    description="Local test service port",
                    minimum_size=8080, maximum_size=8080, data_class=True
                ),
                "resource": PrimitiveData(
                    str, None, name="Resource",
                    description="HTTP resource path",
                    minimum_length=1, maximum_length=2048,
                    regular_expression=r"^/(?!/)[^\r\n]*$",
                    data_class=True
                ),
            },
            data_class=True,
        )

    @property
    def results_schema(self) -> ComplexData:
        return ComplexData(
            data_type=dict,
            value=None,
            name="Results",
            description="HTTP response",
            possible_values={
                "status_code": PrimitiveData(
                    int, None, name="Status code",
                    minimum_size=100, maximum_size=599, data_class=True
                ),
                "reason": PrimitiveData(
                    str, None, name="Reason", maximum_length=256,
                    data_class=True
                ),
                "response": PrimitiveData(
                    str, None, name="Response body",
                    maximum_length=MAX_RESPONSE_BYTES, data_class=True
                ),
                "truncated": PrimitiveData(
                    bool, None, name="Truncated",
                    data_class=True
                ),
            },
            data_class=True,
        )

    def execute(self, parameters: OperationParameters) -> OperationResults:
        if not self.verify_parameters(parameters):
            raise ValueError("Invalid HTTP GET parameters")

        # The destination is deliberately fixed to the local test fixture.
        resource = parameters["resource"]
        connection = http.client.HTTPConnection("127.0.0.1", 8080, timeout=3)
        try:
            connection.request("GET", resource, headers={"User-Agent": "BMC-S/0.2"})
            response = connection.getresponse()
            body = response.read(MAX_RESPONSE_BYTES + 1)
            truncated = len(body) > MAX_RESPONSE_BYTES
            body = body[:MAX_RESPONSE_BYTES]
            results = {
                "status_code": response.status,
                "reason": response.reason or "",
                "response": body.decode("utf-8", errors="replace"),
                "truncated": truncated,
            }
        finally:
            connection.close()

        if not self.verify_results(results):
            raise ValueError("HTTP GET produced results outside its contract")
        return OperationResults(results)
