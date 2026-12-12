import tempfile
import unittest
from pathlib import Path

from src.capability_source import CapabilitySource, CapabilitySourceError


DECLARATION = """
class ExampleModule(ModuleContract):
    CAPABILITY = {
        "module_identification": "module.example",
        "module_version": 1,
        "module_name": "Example",
        "module_description": "Static test capability",
        "parameters": {"type": "object", "properties": {"value": {"type": "string"}}},
        "results": {"type": "object", "properties": {"ok": {"type": "boolean"}}},
    }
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

    def test_discovers_literal_class_declaration_without_importing(self):
        path = self.write_module("example.py", DECLARATION)
        source = CapabilitySource(self.root)

        modules = source.load()

        self.assertEqual(len(modules), 1)
        self.assertEqual(modules[0].module_identification, "module.example")
        self.assertEqual(modules[0].module_version, 1)
        self.assertEqual(modules[0].source_path, str(path))

    def test_does_not_execute_module_code(self):
        marker = self.root / "executed.txt"
        source_code = (
            "from pathlib import Path\n"
            f"Path({str(marker)!r}).write_text('executed')\n"
            + DECLARATION
        )
        self.write_module("side_effect.py", source_code)

        CapabilitySource(self.root).load()

        self.assertFalse(marker.exists())

    def test_only_highest_version_is_exposed(self):
        self.write_module("v1.py", DECLARATION)
        self.write_module(
            "v3.py",
            DECLARATION.replace('"module_version": 1', '"module_version": 3'),
        )
        self.write_module(
            "v2.py",
            DECLARATION.replace('"module_version": 1', '"module_version": 2'),
        )

        source = CapabilitySource(self.root)
        source.load()

        self.assertEqual(source.get("module.example").module_version, 3)
        self.assertFalse(source.is_compatible("module.example", 2))
        self.assertTrue(source.is_compatible("module.example", 3))

    def test_duplicate_identity_and_version_is_rejected_even_if_lower(self):
        self.write_module("v3.py", DECLARATION.replace('"module_version": 1', '"module_version": 3'))
        self.write_module("v2a.py", DECLARATION.replace('"module_version": 1', '"module_version": 2'))
        self.write_module("v2b.py", DECLARATION.replace('"module_version": 1', '"module_version": 2'))

        with self.assertRaises(CapabilitySourceError):
            CapabilitySource(self.root).load()

    def test_non_literal_declaration_is_rejected(self):
        source_code = """
class ExampleModule(ModuleContract):
    CAPABILITY = build_capability()
"""
        self.write_module("example.py", source_code)

        with self.assertRaises(CapabilitySourceError):
            CapabilitySource(self.root).load()

    def test_invalid_version_is_rejected(self):
        source_code = DECLARATION.replace('"module_version": 1', '"module_version": True')
        self.write_module("example.py", source_code)

        with self.assertRaises(CapabilitySourceError):
            CapabilitySource(self.root).load()

    def test_contract_metadata_is_immutable(self):
        source = CapabilitySource(self.root)
        self.write_module("example.py", DECLARATION)
        module = source.load()[0]

        with self.assertRaises(TypeError):
            module.parameters["type"] = "changed"

        exported = module.to_dict()
        exported["parameters"]["type"] = "changed"
        self.assertEqual(source.get("module.example").parameters["type"], "object")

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
