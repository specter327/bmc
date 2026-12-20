import tempfile
import unittest
from pathlib import Path

from src.capability_source import CapabilitySource, CapabilitySourceError


def primitive(data_type, *, name, description=None, minimum_size=None,
              minimum_length=None):
    return {
        "DATA_TYPE": data_type,
        "VALUE": None,
        "NAME": name,
        "DESCRIPTION": description,
        "MAXIMUM_LENGTH": None,
        "MINIMUM_LENGTH": minimum_length,
        "MAXIMUM_SIZE": None,
        "MINIMUM_SIZE": minimum_size,
        "POSSIBLE_VALUES": None,
        "REGULAR_EXPRESSION": None,
        "DATA_CLASS": True,
        "__type__": "PrimitiveData",
    }


def complex_mapping(fields, *, name):
    return {
        "DATA_TYPE": "dict",
        "NAME": name,
        "DESCRIPTION": None,
        "VALUE": None,
        "MAXIMUM_LENGTH": None,
        "MINIMUM_LENGTH": None,
        "POSSIBLE_VALUES": {
            key: {"__type__": "PrimitiveData", "content": schema}
            for key, schema in fields.items()
        },
        "DATA_CLASS": True,
        "VALIDATION_MODE": "any",
        "__type__": "ComplexData",
    }


PARAMETERS_SCHEMA = complex_mapping(
    {
        "name": primitive("str", name="Name", minimum_length=1),
        "count": primitive("int", name="Count", minimum_size=1),
    },
    name="Parameters",
)
RESULTS_SCHEMA = complex_mapping(
    {"ok": primitive("bool", name="Success")},
    name="Results",
)


def capability(version=1, parameters=None, results=None, identification="module.example"):
    return f"""
from src.module_contract import ModuleContract

class ExampleModule(ModuleContract):
    CAPABILITY = {{
        "module_identification": "{identification}",
        "module_version": {version},
        "module_name": "Example",
        "module_description": "DataValue-backed test capability",
        "parameters": {parameters if parameters is not None else PARAMETERS_SCHEMA!r},
        "results": {results if results is not None else RESULTS_SCHEMA!r},
    }}

    def execute(self, parameters):
        return parameters

    def verify_parameters(self, parameters):
        return True

    def verify_results(self, results):
        return True
"""


class CapabilitySourceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def write_module(self, relative_path, source):
        path = self.root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding="utf-8")
        return path

    def test_discovers_declaration_and_restores_datavalue_schemas(self):
        path = self.write_module("example.py", capability())
        source = CapabilitySource(self.root)

        modules = source.load()

        self.assertEqual(len(modules), 1)
        module = modules[0]
        self.assertEqual(module.module_identification, "module.example")
        self.assertEqual(module.module_version, 1)
        self.assertEqual(module.source_path, str(path))
        self.assertTrue(module.validate_parameters({"name": "node-a", "count": 2}))
        self.assertTrue(module.validate_results({"ok": True}))

    def test_dynamic_import_executes_module_code(self):
        marker = self.root / "executed.txt"
        source_code = (
            "from pathlib import Path\n"
            f"Path({str(marker)!r}).write_text('executed')\n"
            + capability()
        )
        self.write_module("side_effect.py", source_code)

        CapabilitySource(self.root).load()

        self.assertTrue(marker.exists())

    def test_repeated_load_does_not_reexecute_cached_modules(self):
        marker = self.root / "executed.txt"
        source_code = (
            f"open({str(marker)!r}, 'a', encoding='utf-8').write('x')\n"
            + capability()
        )
        self.write_module("example.py", source_code)
        source = CapabilitySource(self.root)

        source.load()
        source.load()

        self.assertEqual(marker.read_text(encoding="utf-8"), "x")

    def test_repository_package_initializer_is_executed(self):
        marker = self.root / "package_initialized.txt"
        self.write_module(
            "__init__.py",
            f"from pathlib import Path\nPath({str(marker)!r}).write_text('initialized')\n",
        )
        self.write_module("example.py", capability())

        CapabilitySource(self.root).load()

        self.assertEqual(marker.read_text(encoding="utf-8"), "initialized")

    def test_package_relative_imports_are_supported(self):
        self.write_module(
            "nested/contract.py",
            "from src.module_contract import ModuleContract\n",
        )
        module_source = capability().replace(
            "from src.module_contract import ModuleContract",
            "from .contract import ModuleContract",
        )
        self.write_module("nested/__init__.py", module_source)

        modules = CapabilitySource(self.root).load()

        self.assertEqual([item.module_identification for item in modules],
                         ["module.example"])

    def test_same_named_foreign_base_is_not_accepted(self):
        source_code = """
class ModuleContract:
    pass

class ForeignModule(ModuleContract):
    CAPABILITY = {"not": "a BMC declaration"}
"""
        self.write_module("foreign.py", source_code)

        self.assertEqual(CapabilitySource(self.root).load(), ())

    def test_classes_imported_from_helpers_are_not_discovered_twice(self):
        self.write_module("support.py", capability())
        self.write_module("consumer.py", "from .support import ExampleModule\n")

        modules = CapabilitySource(self.root).load()

        self.assertEqual(len(modules), 1)
        self.assertEqual(modules[0].module_identification, "module.example")

    def test_multiple_capability_classes_in_one_file_are_discovered(self):
        first = capability()
        second = capability(identification="module.second").replace(
            "class ExampleModule", "class SecondModule"
        )
        self.write_module("multiple.py", first + "\n" + second)

        modules = CapabilitySource(self.root).load()

        self.assertEqual(
            {item.module_identification for item in modules},
            {"module.example", "module.second"},
        )

    def test_data_value_constraints_are_enforced(self):
        self.write_module("example.py", capability())
        module = CapabilitySource(self.root).load()[0]

        self.assertFalse(module.validate_parameters({"name": "", "count": 2}))
        self.assertFalse(module.validate_parameters({"name": "node-a", "count": 0}))
        self.assertFalse(module.validate_results({"ok": "yes"}))

    def test_root_mapping_requires_exact_keys(self):
        self.write_module("example.py", capability())
        module = CapabilitySource(self.root).load()[0]

        self.assertFalse(
            module.validate_parameters({"name": "node-a", "count": 2, "extra": True})
        )
        self.assertFalse(module.validate_parameters({"name": "node-a"}))

    def test_only_highest_version_is_exposed(self):
        self.write_module("v1.py", capability(1))
        self.write_module("v3.py", capability(3))
        self.write_module("v2.py", capability(2))

        source = CapabilitySource(self.root)
        source.load()

        self.assertEqual(source.get("module.example").module_version, 3)
        self.assertFalse(source.is_compatible("module.example", 2))
        self.assertTrue(source.is_compatible("module.example", 3))

    def test_duplicate_identity_and_version_is_rejected_even_if_lower(self):
        self.write_module("v3.py", capability(3))
        self.write_module("v2a.py", capability(2))
        self.write_module("v2b.py", capability(2))

        with self.assertRaises(CapabilitySourceError):
            CapabilitySource(self.root).load()

    def test_import_failure_is_reported_as_capability_source_error(self):
        self.write_module(
            "example.py",
            """
from src.module_contract import ModuleContract

class ExampleModule(ModuleContract):
    CAPABILITY = build_capability()
""",
        )

        with self.assertRaises(CapabilitySourceError):
            CapabilitySource(self.root).load()

    def test_invalid_version_is_rejected(self):
        self.write_module("example.py", capability("True"))

        with self.assertRaises(CapabilitySourceError):
            CapabilitySource(self.root).load()

    def test_non_datavalue_schema_is_rejected(self):
        self.write_module(
            "example.py",
            capability(parameters={"type": "object", "properties": {}}),
        )

        with self.assertRaises(CapabilitySourceError):
            CapabilitySource(self.root).load()

    def test_schema_must_be_in_template_mode(self):
        schema = dict(PARAMETERS_SCHEMA)
        schema["DATA_CLASS"] = False
        self.write_module("example.py", capability(parameters=schema))

        with self.assertRaises(CapabilitySourceError):
            CapabilitySource(self.root).load()

    def test_malformed_nested_datavalue_schema_is_wrapped(self):
        schema = dict(PARAMETERS_SCHEMA)
        schema["POSSIBLE_VALUES"] = dict(schema["POSSIBLE_VALUES"])
        schema["POSSIBLE_VALUES"]["name"] = {
            "__type__": "PrimitiveData"
        }
        self.write_module("example.py", capability(parameters=schema))

        with self.assertRaisesRegex(CapabilitySourceError, "Invalid DataValue schema"):
            CapabilitySource(self.root).load()

    def test_contract_metadata_is_immutable(self):
        self.write_module("example.py", capability())
        module = CapabilitySource(self.root).load()[0]

        with self.assertRaises(TypeError):
            module.parameters["DATA_TYPE"] = "list"

        exported = module.to_dict()
        exported["parameters"]["DATA_TYPE"] = "list"
        self.assertEqual(module.parameters["DATA_TYPE"], "dict")

    def test_unknown_module_is_not_compatible(self):
        source = CapabilitySource(self.root)
        source.load()
        self.assertFalse(source.is_compatible("missing", 1))

    def test_nonexistent_repository_is_rejected(self):
        with self.assertRaises(CapabilitySourceError):
            CapabilitySource(self.root / "missing").load()

    def test_non_module_classes_are_ignored(self):
        self.write_module(
            "ordinary.py",
            'class Ordinary:\n    CAPABILITY = {"not": "a module"}\n',
        )
        self.assertEqual(CapabilitySource(self.root).load(), ())


if __name__ == "__main__":
    unittest.main()
