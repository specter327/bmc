# Operacion: GET
# Descripcion: Realiza una solicitud del protocolo: HTTP, mediante el metodo: GET, sobre una conexion: TCP, al destino indicado.
# Parametros:
#   1. Protocolo: HTTP/HTTPS | str
#   2. Direccion: IPv4/IPv6/DNS | str
#   3. Puerto: 0-65535 | int
#   4. Recurso: ruta (p. Ej: /index.html | /app/resource.iso) | str
# Resultados:
#   1. Codigo de estado en respuesta | int
#   2. Respuesta recibida | str

from datavalue import PrimitiveData, ComplexData, ValidationMode
from ..contracts import *
import requests

# Datos primitivos
protocol = PrimitiveData(
	data_type=str,
	value=None,
	name="Protocol",
	description="Application protocol to interact",
	possible_values=("HTTP", "HTTPS"),
	data_class=True
)

address = PrimitiveData(
	data_type=str,
	value=None,
	name="Address",
	description="Address to connect",
	#regular_expression="...", Necesitamos colocar una expresion regular que cumpla con: IPv4, IPv6, o DNS
	data_class=True
)

port = PrimitiveData(
	data_type=int,
	value=None,
	name="Port",
	description="Port to connect",
	maximum_size=65535,
	minimum_size=1,
	data_class=True
)

resource = PrimitiveData(
	data_type=str,
	value=None,
	name="Resource",
	description="Resource description to request",
	data_class=True
)

response_status_code = PrimitiveData(
	data_type=int,
	value=None,
	name="Response status code",
	description="Response status code returned from the target",
	data_class=True	
)

response_text = PrimitiveData(
	data_type=str,
	value=None,
	name="Response text",
	description="Response text returned from the target",
	data_class=True
)

# Parametros
GetParameters = ComplexData(
	data_type=dict,
	value=None,
	name="Parameters",
	description="Operation parameters",
	possible_values={
		"protocol":protocol,
		"address":address,
		"port":port,
		"resource":resource
	},
	validation_mode=ValidationMode.ANY,
	data_class=True
)

GetResults = ComplexData(
	data_type=dict,
	value=None,
	name="Results",
	description="Operation results",
	possible_values={
		"status_code":response_status_code,
		"response":response_text
	},
	validation_mode=ValidationMode.ANY,
	data_class=True
)

# Modulo
class GetModule(ModuleContract):
	MODULE_IDENTIFICATION = "01a26964-892f-7be8-b532-3d64f20b6ad7"

	@property
	def module_identification(self):
		return self.MODULE_IDENTIFICATION
	
	def verify_parameters(self, parameters):
		try:
			GetParameters.validate(parameters)
			return True
		except:
			return False

	def verify_results(self, results):
		try:
			GetResults.validate(results)
			return True
		except:
			return False

	def execute(self, parameters):
		protocol = parameters.get("protocol").lower()
		address = parameters.get("address").lower()
		port = parameters.get("port")
		resource = parameters.get("resource")

		response = requests.get(
			url=f"{protocol}://{address}:{port}/{resource}"
		)

		return {
			"status_code":response.status_code,
			"response":response.text
		}