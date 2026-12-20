import json
import unittest

from src.entity import (
    Entity,
    HardwareProfile,
    Identity,
    NetworkInterfaceProfile,
    NetworkProfile,
    OperativeSystem,
    Profile,
    Role,
    SoftwareProfile,
)


def sample_profile():
    return Profile(
        software_profile=SoftwareProfile(
            operative_system=OperativeSystem.LINUX,
            version="6.8.0",
            details="Ubuntu",
            hostname="test-host",
        ),
        hardware_profile=HardwareProfile(
            ram_bytes=8 * 1024**3,
            cpu="Test CPU",
            gpu="UNKNOWN",
        ),
        network_profile=NetworkProfile(
            interfaces=[
                NetworkInterfaceProfile(
                    name="eth0",
                    addresses=["192.0.2.10", "2001:db8::10"],
                )
            ]
        ),
    )


class ProfileSerializationTests(unittest.TestCase):
    def test_profile_dict_round_trip(self):
        profile = sample_profile()
        self.assertEqual(Profile.from_dict(profile.to_dict()), profile)

    def test_profile_json_round_trip(self):
        profile = sample_profile()
        self.assertEqual(Profile.from_json(profile.to_json()), profile)

    def test_unknown_values_are_preserved(self):
        profile = Profile(
            software_profile=SoftwareProfile(
                OperativeSystem.UNKNOWN, "UNKNOWN", "UNKNOWN", "UNKNOWN"
            ),
            hardware_profile=HardwareProfile("UNKNOWN"),
            network_profile=NetworkProfile(
                [NetworkInterfaceProfile("UNKNOWN", ["UNKNOWN"])]
            ),
        )
        self.assertEqual(Profile.from_dict(profile.to_dict()), profile)

    def test_ram_rejects_negative_boolean_and_float(self):
        for invalid in (-1, True, 1.5, None):
            with self.subTest(value=invalid):
                with self.assertRaises(ValueError):
                    HardwareProfile.from_dict({"ram_bytes": invalid})

    def test_ram_accepts_non_negative_integer_and_unknown(self):
        self.assertEqual(HardwareProfile.from_dict({"ram_bytes": 0}).ram_bytes, 0)
        self.assertEqual(HardwareProfile.from_dict({"ram_bytes": "UNKNOWN"}).ram_bytes, "UNKNOWN")

    def test_interface_addresses_must_be_strings(self):
        with self.assertRaises(ValueError):
            NetworkInterfaceProfile.from_dict({"name": "eth0", "addresses": ["192.0.2.1", 42]})

    def test_interface_name_must_not_be_empty(self):
        with self.assertRaises(ValueError):
            NetworkInterfaceProfile.from_dict({"name": " "})

    def test_profile_requires_all_subprofiles(self):
        with self.assertRaises(ValueError):
            Profile.from_dict({"software_profile": {}})

    def test_profile_rejects_non_object_json(self):
        with self.assertRaises(ValueError):
            Profile.from_json("[]")

    def test_profile_rejects_malformed_json(self):
        with self.assertRaises(ValueError):
            Profile.from_json("{not-json")


class IdentityTests(unittest.TestCase):
    def test_create_generates_uuidv7(self):
        identity = Identity.create()
        self.assertEqual(identity.logical_identification.split("-")[2][0], "7")

    def test_uuidv4_is_rejected(self):
        with self.assertRaises(ValueError):
            Identity("00000000-0000-4000-8000-000000000001")

    def test_optional_ed25519_public_key_round_trip(self):
        identity = Identity(
            "00000000-0000-7000-8000-000000000001",
            cryptographic_public_key="encoded-public-key",
        )
        self.assertEqual(Identity.from_dict(identity.to_dict()), identity)


class EntitySerializationTests(unittest.TestCase):
    def test_entity_round_trip(self):
        entity = Entity(
            identity=Identity("00000000-0000-7000-8000-000000000001"),
            profile=sample_profile(),
            role=Role.SERVER,
        )
        self.assertEqual(Entity.from_dict(entity.to_dict()), entity)
        self.assertEqual(Entity.from_json(entity.to_json()), entity)

    def test_entity_requires_identity_profile_and_role(self):
        with self.assertRaises(ValueError):
            Entity(identity=None, profile=sample_profile(), role=Role.SERVER)
        with self.assertRaises(ValueError):
            Entity(identity=Identity.create(), profile=None, role=Role.SERVER)
        with self.assertRaises(ValueError):
            Entity(identity=Identity.create(), profile=sample_profile(), role=None)

    def test_entity_from_dict_requires_all_components(self):
        with self.assertRaises(ValueError):
            Entity.from_dict({})

    def test_entity_rejects_unknown_role(self):
        data = {
            "identity": Identity.create().to_dict(),
            "profile": sample_profile().to_dict(),
            "role": "USER",
        }
        with self.assertRaises(ValueError):
            Entity.from_dict(data)

    def test_entity_rejects_non_object_json(self):
        with self.assertRaises(ValueError):
            Entity.from_json(json.dumps(["not", "an", "entity"]))


if __name__ == "__main__":
    unittest.main()
