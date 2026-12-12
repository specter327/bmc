import os
import unittest
from unittest.mock import patch

from src.knowledge_source import (
    KnowledgeSource,
    KnowledgeSourceConfig,
    KnowledgeSourceError,
)


class KnowledgeSourceConfigTests(unittest.TestCase):
    def test_rejects_invalid_port(self):
        with self.assertRaises(ValueError):
            KnowledgeSourceConfig("db.example", 70000, "bmc", "bmc", "secret")

    def test_rejects_non_verifying_tls_modes(self):
        with self.assertRaises(ValueError):
            KnowledgeSourceConfig(
                "db.example", 5432, "bmc", "bmc", "secret", sslmode="disable"
            )

    def test_from_env_reads_password_without_defaulting_it(self):
        values = {
            "BMC_KNOWLEDGE_DB_HOST": "db.example",
            "BMC_KNOWLEDGE_DB_PORT": "5432",
            "BMC_KNOWLEDGE_DB_USER": "bmc",
            "BMC_KNOWLEDGE_DB_NAME": "bmc",
            "BMC_KNOWLEDGE_DB_PASSWORD": "secret-value",
        }
        with patch.dict(os.environ, values, clear=True):
            config = KnowledgeSourceConfig.from_env()
        self.assertEqual(config.password, "secret-value")
        self.assertEqual(config.sslmode, "verify-full")

    def test_from_env_reports_missing_variables(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(KnowledgeSourceError):
                KnowledgeSourceConfig.from_env()


class KnowledgeSourceValidationTests(unittest.TestCase):
    def setUp(self):
        self.config = KnowledgeSourceConfig(
            "db.example", 5432, "bmc", "bmc", "secret"
        )
        self.source = KnowledgeSource(self.config, connect=lambda **kwargs: None)

    def test_profile_requires_identity_and_profile(self):
        class EmptyEntity:
            identity = None
            profile = None
            role = None

        with self.assertRaises(ValueError):
            self.source.save_entity_profile(EmptyEntity())

    def test_audit_event_requires_actor_and_action(self):
        with self.assertRaises(ValueError):
            self.source.record_audit_event("", "profile.updated")
        with self.assertRaises(ValueError):
            self.source.record_audit_event("operator", "")

    def test_audit_details_must_be_dictionary(self):
        with self.assertRaises(ValueError):
            self.source.record_audit_event("operator", "event", ["invalid"])

    def test_json_rejects_non_serializable_values(self):
        with self.assertRaises(ValueError):
            self.source._json({"bad": object()}, "details")


if __name__ == "__main__":
    unittest.main()
