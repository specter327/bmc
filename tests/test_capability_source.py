import json
import tempfile
import unittest
from pathlib import Path

from src.capability_source import CapabilityModule, CapabilitySource, CapabilitySourceError


def manifest(version=1, identification="module.example"):
    return {
        "module_identification": identification,
        "module_version": version,
        "module_name": "Example",
        "module_description": "Metadata-only test capability",
        "parameters": {"type": "object", "properties": {}},
        "results": {"type": "object", "properties": {}},
    }


class CapabilitySourceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def write_manifest(self, relative_path, data):
        path = self.root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")

    def test_loads_catalog(self):
        self.write_manifest("one/module.json", manifest())
        source = CapabilitySource(self.root)
        self.assertEqual(len(source.load()), 1)
        self.assertEqual(source.get("module.example").module_version, 1)

    def test_only_highest_version_is_exposed(self):
        self.write_manifest("v1/module.json", manifest(1))
        self.write_manifest("v3/module.json", manifest(3))
        self.write_manifest("v2/module.json", manifest(2))
        source = CapabilitySource(self.root)
        source.load()
        self.assertEqual(source.get("module.example").module_version, 3)
        self.assertFalse(source.is_compatible("module.example", 2))
        self.assertTrue(source.is_compatible("module.example", 3))

    def test_duplicate_identity_and_version_is_rejected(self):
        self.write_manifest("a/module.json", manifest(2))
        self.write_manifest("b/module.json", manifest(2))
        with self.assertRaises(CapabilitySourceError):
            CapabilitySource(self.root).load()

    def test_invalid_version_is_rejected(self):
        data = manifest()
        data["module_version"] = True
        with self.assertRaises(CapabilitySourceError):
            CapabilityModule.from_dict(data)

    def test_contract_sections_must_be_objects(self):
        data = manifest()
        data["parameters"] = []
        with self.assertRaises(CapabilitySourceError):
            CapabilityModule.from_dict(data)

    def test_unknown_module_is_not_compatible(self):
        source = CapabilitySource(self.root)
        source.load()
        self.assertFalse(source.is_compatible("missing", 1))

    def test_nonexistent_repository_is_rejected(self):
        with self.assertRaises(CapabilitySourceError):
            CapabilitySource(self.root / "missing").load()


if __name__ == "__main__":
    unittest.main()
