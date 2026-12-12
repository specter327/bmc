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
        restored = Profile.from_json(profile.to_json())
        self.assertEqual(restored, profile)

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
        self.assertEqual(
            HardwareProfile.from_dict({"ram_bytes": "UNKNOWN"}).ram_bytes,
            "UNKNOWN",
        )

    def test_interface_addresses_must_be_strings(self):
        with self.assertRaises(ValueError):
            NetworkInterfaceProfile.from_dict(
                {"name": "eth0", "addresses": ["192.0.2.1", 42]}
            )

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


class EntitySerializationTests(unittest.TestCase):
    def test_entity_round_trip_with_profile(self):
        entity = Entity(
            identity=Identity("00000000-0000-7000-8000-000000000001"),
            role=Role.SERVER,
            profile=sample_profile(),
        )
        self.assertEqual(Entity.from_dict(entity.to_dict()).to_dict(), entity.to_dict())
        self.assertEqual(Entity.from_json(entity.to_json()).to_dict(), entity.to_dict())

    def test_entity_allows_absent_optional_sections(self):
        self.assertEqual(Entity.from_dict({}).to_dict(), {
            "identity": None,
            "role": None,
            "profile": None,
        })

    def test_entity_rejects_invalid_identity_instead_of_silently_dropping_it(self):
        with self.assertRaises(ValueError):
            Entity.from_dict({"identity": {"logical_identification": ""}})

    def test_entity_rejects_unknown_role(self):
        with self.assertRaises(ValueError):
            Entity.from_dict({"role": "UNKNOWN_ROLE"})

    def test_entity_rejects_non_object_json(self):
        with self.assertRaises(ValueError):
            Entity.from_json(json.dumps(["not", "an", "entity"]))


if __name__ == "__main__":
    unittest.main()
