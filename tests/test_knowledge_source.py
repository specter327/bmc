import os
import unittest
from unittest.mock import patch

from src.knowledge_source import (
    KnowledgeSource,
    KnowledgeSourceConfig,
    KnowledgeSourceError,
)


class FakeCursor:
    def __init__(self, fetchone_result=None):
        self.statements = []
        self.fetchone_result = fetchone_result

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def execute(self, statement, parameters=None):
        self.statements.append((statement, parameters))

    def fetchone(self):
        return self.fetchone_result


class FakeConnection:
    def __init__(self, cursor):
        self._cursor = cursor

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def cursor(self):
        return self._cursor


class FakeEntityIdentity:
    logical_identification = "entity-001"


class FakeProfile:
    def to_dict(self):
        return {"hostname": "test-host", "platform": "linux"}


class FakeRole:
    value = "client"


class FakeEntity:
    identity = FakeEntityIdentity()
    profile = FakeProfile()
    role = FakeRole()


class KnowledgeSourceConfigTests(unittest.TestCase):
    def test_rejects_invalid_port(self):
        with self.assertRaises(ValueError):
            KnowledgeSourceConfig("db.example", 70000, "bmc", "bmc", "secret")

    def test_rejects_non_verifying_tls_modes(self):
        with self.assertRaises(ValueError):
            KnowledgeSourceConfig(
                "db.example", 5432, "bmc", "bmc", "secret", sslmode="disable"
            )

    def test_password_is_not_in_config_repr(self):
        config = KnowledgeSourceConfig(
            "db.example", 5432, "bmc", "bmc", "secret-value"
        )
        self.assertNotIn("secret-value", repr(config))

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


class KnowledgeSourceDatabaseOperationTests(unittest.TestCase):
    def setUp(self):
        self.config = KnowledgeSourceConfig(
            "db.example", 5432, "bmc", "bmc", "secret"
        )
        self.cursor = FakeCursor()
        self.connect_calls = []

        def connect(**kwargs):
            self.connect_calls.append(kwargs)
            return FakeConnection(self.cursor)

        self.source = KnowledgeSource(self.config, connect=connect)

    def test_save_entity_profile_executes_parameterized_upsert(self):
        self.source.save_entity_profile(FakeEntity())

        self.assertEqual(len(self.cursor.statements), 1)
        statement, parameters = self.cursor.statements[0]
        self.assertIn("INSERT INTO bmc_entity_profiles", statement)
        self.assertIn("ON CONFLICT (entity_id) DO UPDATE", statement)
        self.assertEqual(parameters[0:2], ("entity-001", "client"))
        self.assertIn('"hostname":"test-host"', parameters[2])
        self.assertEqual(self.connect_calls[0]["sslmode"], "verify-full")

    def test_get_entity_profile_returns_stored_record(self):
        expected_profile = {"hostname": "test-host"}
        self.cursor.fetchone_result = (
            "entity-001", "client", expected_profile, "2026-12-12T00:00:00Z"
        )

        result = self.source.get_entity_profile("entity-001")

        self.assertEqual(result["entity_id"], "entity-001")
        self.assertEqual(result["role"], "client")
        self.assertEqual(result["profile"], expected_profile)
        statement, parameters = self.cursor.statements[0]
        self.assertIn("WHERE entity_id = %s", statement)
        self.assertEqual(parameters, ("entity-001",))

    def test_get_entity_profile_returns_none_when_missing(self):
        self.cursor.fetchone_result = None
        self.assertIsNone(self.source.get_entity_profile("missing"))

    def test_record_audit_event_executes_parameterized_insert(self):
        self.source.record_audit_event(
            "operator", "entity.profile.persisted", {"entity_id": "entity-001"}
        )

        self.assertEqual(len(self.cursor.statements), 1)
        statement, parameters = self.cursor.statements[0]
        self.assertIn("INSERT INTO bmc_audit_events", statement)
        self.assertEqual(parameters[0:2], ("operator", "entity.profile.persisted"))
        self.assertIn('"entity_id":"entity-001"', parameters[2])

    def test_initialize_schema_executes_all_ddl_statements(self):
        self.source.initialize_schema()
        self.assertEqual(len(self.cursor.statements), 6)
        combined = "\n".join(statement for statement, _ in self.cursor.statements)
        self.assertIn("CREATE TABLE IF NOT EXISTS bmc_entity_profiles", combined)
        self.assertIn("CREATE TABLE IF NOT EXISTS bmc_audit_events", combined)
        self.assertIn("CREATE INDEX IF NOT EXISTS bmc_audit_events_created_at_idx", combined)
        self.assertIn("CREATE TABLE IF NOT EXISTS bmc_tasks", combined)
        self.assertIn("CREATE TABLE IF NOT EXISTS bmc_campaigns", combined)


if __name__ == "__main__":
    unittest.main()
