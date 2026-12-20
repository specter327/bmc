import tempfile
import unittest
from pathlib import Path

from datavalue import PrimitiveData

from src.capability_source import CapabilitySource


class ModulePackageDiscoveryTests(unittest.TestCase):
    def test_package_initializer_is_the_module_interface(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            package = root / "sample"
            package.mkdir()
            (package / "__init__.py").write_text(
                '''
from datavalue import PrimitiveData
from src.module_contract import ModuleContract

_SCHEMA = PrimitiveData(
    data_type=str, value=None, name="value",
    description="A string value", data_class=True
)

class SampleModule(ModuleContract):
    CAPABILITY = {
        "module_identification": "module.sample",
        "module_version": 1,
        "module_name": "Sample",
        "module_description": "Package interface test",
        "parameters": _SCHEMA.to_dict(),
        "results": _SCHEMA.to_dict(),
    }
''',
                encoding="utf-8",
            )

            source = CapabilitySource(root)
            modules = source.load()

            self.assertEqual(len(modules), 1)
            self.assertEqual(modules[0].module_identification, "module.sample")
            self.assertTrue(modules[0].validate_parameters("input"))
            self.assertEqual(Path(modules[0].source_path).name, "__init__.py")


if __name__ == "__main__":
    unittest.main()
