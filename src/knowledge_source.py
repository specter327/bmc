"""PostgreSQL persistence for explicitly submitted entities, tasks, campaigns, and audit events.

This component is a storage adapter only. It does not discover clients, collect
profiles, transport telemetry, schedule work, or coordinate task execution.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
from typing import Any, Callable, Optional


class KnowledgeSourceError(RuntimeError):
    """Base error for KnowledgeSource configuration and persistence."""


@dataclass(frozen=True)
class KnowledgeSourceConfig:
    host: str
    port: int
    user: str
    database: str
    password: str = field(repr=False)
    sslmode: str = "verify-full"
    connect_timeout: int = 10

    def __post_init__(self) -> None:
        if not isinstance(self.host, str) or not self.host.strip():
            raise ValueError("host must be a non-empty string")
        if not isinstance(self.user, str) or not self.user.strip():
            raise ValueError("user must be a non-empty string")
        if not isinstance(self.database, str) or not self.database.strip():
            raise ValueError("database must be a non-empty string")
        if not isinstance(self.password, str) or not self.password:
            raise ValueError("password must be a non-empty string")
        if type(self.port) is not int or not 1 <= self.port <= 65535:
            raise ValueError("port must be an integer between 1 and 65535")
        if self.sslmode not in {"verify-full", "verify-ca"}:
            raise ValueError("sslmode must be verify-full or verify-ca")
        if type(self.connect_timeout) is not int or self.connect_timeout < 1:
            raise ValueError("connect_timeout must be a positive integer")

    @classmethod
    def from_env(cls, prefix: str = "BMC_KNOWLEDGE_DB_") -> "KnowledgeSourceConfig":
        """Load connection settings from environment; never reads a password from source."""
        required = ("HOST", "PORT", "USER", "NAME", "PASSWORD")
        missing = [key for key in required if not os.environ.get(prefix + key)]
        if missing:
            raise KnowledgeSourceError(
                "Missing database environment variables: "
                + ", ".join(prefix + key for key in missing)
            )
        try:
            port = int(os.environ[prefix + "PORT"])
            timeout = int(os.environ.get(prefix + "CONNECT_TIMEOUT", "10"))
        except ValueError as exc:
            raise KnowledgeSourceError("Database port and timeout must be integers") from exc
        return cls(
            host=os.environ[prefix + "HOST"],
            port=port,
            user=os.environ[prefix + "USER"],
            database=os.environ[prefix + "NAME"],
            password=os.environ[prefix + "PASSWORD"],
            sslmode=os.environ.get(prefix + "SSLMODE", "verify-full"),
            connect_timeout=timeout,
        )


class KnowledgeSource:
    """Authoritative persistence for explicitly submitted profiles and audit records.

    A connection is opened per operation. The injected connect callable is useful
    for tests; production defaults to psycopg 3 with certificate/hostname checking.
    """

    def __init__(
        self,
        config: KnowledgeSourceConfig,
        connect: Optional[Callable[..., Any]] = None,
    ) -> None:
        self.config = config
        self._connect = connect

    def _connection(self):
        connect = self._connect
        if connect is None:
            try:
                import psycopg
            except ImportError as exc:
                raise KnowledgeSourceError(
                    "PostgreSQL driver missing; install requirements.txt"
                ) from exc
            connect = psycopg.connect
        return connect(
            host=self.config.host,
            port=self.config.port,
            user=self.config.user,
            dbname=self.config.database,
            password=self.config.password,
            sslmode=self.config.sslmode,
            connect_timeout=self.config.connect_timeout,
        )

    @staticmethod
    def _json(value: Any, name: str) -> str:
        try:
            return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{name} must be JSON serializable") from exc

    def initialize_schema(self) -> None:
        """Create the storage tables. Requires DDL privileges on the configured database."""
        statements = (
            """
            CREATE TABLE IF NOT EXISTS bmc_entity_profiles (
                entity_id TEXT PRIMARY KEY,
                role TEXT NULL,
                profile JSONB NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS bmc_audit_events (
                event_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                actor TEXT NOT NULL,
                action TEXT NOT NULL,
                details JSONB NOT NULL DEFAULT '{}'::jsonb,
                created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE INDEX IF NOT EXISTS bmc_audit_events_created_at_idx
            ON bmc_audit_events (created_at DESC)
            """,
            """
            CREATE TABLE IF NOT EXISTS bmc_tasks (
                task_id TEXT PRIMARY KEY,
                campaign_id TEXT NULL,
                status TEXT NOT NULL,
                document JSONB NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE INDEX IF NOT EXISTS bmc_tasks_campaign_id_idx
            ON bmc_tasks (campaign_id)
            """,
            """
            CREATE TABLE IF NOT EXISTS bmc_campaigns (
                campaign_id TEXT PRIMARY KEY,
                document JSONB NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """,
        )
        try:
            with self._connection() as connection:
                with connection.cursor() as cursor:
                    for statement in statements:
                        cursor.execute(statement)
        except Exception as exc:
            raise KnowledgeSourceError("Could not initialize KnowledgeSource schema") from exc

    def save_entity_profile(self, entity: Any) -> None:
        """Persist an Entity supplied explicitly by the caller; no collection is performed."""
        identity = getattr(entity, "identity", None)
        profile = getattr(entity, "profile", None)
        if identity is None or profile is None:
            raise ValueError("entity must contain identity and profile")
        entity_id = getattr(identity, "logical_identification", None)
        if not isinstance(entity_id, str) or not entity_id.strip():
            raise ValueError("entity identity is invalid")
        profile_json = self._json(profile.to_dict(), "profile")
        role = getattr(getattr(entity, "role", None), "value", None)
        try:
            with self._connection() as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO bmc_entity_profiles (entity_id, role, profile)
                        VALUES (%s, %s, %s::jsonb)
                        ON CONFLICT (entity_id) DO UPDATE SET
                            role = EXCLUDED.role,
                            profile = EXCLUDED.profile,
                            updated_at = CURRENT_TIMESTAMP
                        """,
                        (entity_id, role, profile_json),
                    )
        except Exception as exc:
            raise KnowledgeSourceError("Could not persist entity profile") from exc

    def get_entity_profile(self, entity_id: str) -> Optional[dict[str, Any]]:
        """Return a stored profile document, or None when the identity is unknown."""
        if not isinstance(entity_id, str) or not entity_id.strip():
            raise ValueError("entity_id must be a non-empty string")
        try:
            with self._connection() as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT entity_id, role, profile, updated_at "
                        "FROM bmc_entity_profiles WHERE entity_id = %s",
                        (entity_id,),
                    )
                    row = cursor.fetchone()
            if row is None:
                return None
            profile = row[2]
            if isinstance(profile, str):
                profile = json.loads(profile)
            return {
                "entity_id": row[0],
                "role": row[1],
                "profile": profile,
                "updated_at": row[3],
            }
        except Exception as exc:
            raise KnowledgeSourceError("Could not read entity profile") from exc

    def record_audit_event(
        self, actor: str, action: str, details: Optional[dict[str, Any]] = None
    ) -> None:
        """Append an explicit audit event; records are append-only through this API."""
        if not isinstance(actor, str) or not actor.strip():
            raise ValueError("actor must be a non-empty string")
        if not isinstance(action, str) or not action.strip():
            raise ValueError("action must be a non-empty string")
        if details is None:
            details = {}
        if not isinstance(details, dict):
            raise ValueError("details must be a dictionary")
        details_json = self._json(details, "details")
        try:
            with self._connection() as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO bmc_audit_events (actor, action, details)
                        VALUES (%s, %s, %s::jsonb)
                        """,
                        (actor, action, details_json),
                    )
        except Exception as exc:
            raise KnowledgeSourceError("Could not append audit event") from exc


    def save_task(self, task: Any) -> None:
        """Persist a task document supplied explicitly by BMC-O."""
        from src.types import Task

        if not isinstance(task, Task):
            raise ValueError("task must be a Task instance")
        document = self._json(task.to_dict(), "task")
        try:
            with self._connection() as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO bmc_tasks (task_id, campaign_id, status, document)
                        VALUES (%s, %s, %s, %s::jsonb)
                        ON CONFLICT (task_id) DO UPDATE SET
                            campaign_id = EXCLUDED.campaign_id,
                            status = EXCLUDED.status,
                            document = EXCLUDED.document,
                            updated_at = CURRENT_TIMESTAMP
                        """,
                        (task.task_identification, task.campaign_identification,
                         task.task_status.value, document),
                    )
        except Exception as exc:
            raise KnowledgeSourceError("Could not persist task") from exc

    def get_task(self, task_id: str) -> Optional[dict[str, Any]]:
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("task_id must be a non-empty string")
        try:
            with self._connection() as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT document FROM bmc_tasks WHERE task_id = %s",
                        (task_id,),
                    )
                    row = cursor.fetchone()
            if row is None:
                return None
            document = row[0]
            return json.loads(document) if isinstance(document, str) else document
        except Exception as exc:
            raise KnowledgeSourceError("Could not read task") from exc

    def list_tasks(self, *, campaign_id: Optional[str] = None) -> list[dict[str, Any]]:
        try:
            with self._connection() as connection:
                with connection.cursor() as cursor:
                    if campaign_id is None:
                        cursor.execute(
                            "SELECT document FROM bmc_tasks ORDER BY created_at, task_id"
                        )
                    else:
                        cursor.execute(
                            "SELECT document FROM bmc_tasks WHERE campaign_id = %s "
                            "ORDER BY created_at, task_id",
                            (campaign_id,),
                        )
                    rows = cursor.fetchall()
            return [
                json.loads(row[0]) if isinstance(row[0], str) else row[0]
                for row in rows
            ]
        except Exception as exc:
            raise KnowledgeSourceError("Could not list tasks") from exc

    def save_campaign(self, campaign: Any) -> None:
        """Persist campaign metadata and its task documents in one transaction."""
        from src.types import Campaign

        if not isinstance(campaign, Campaign):
            raise ValueError("campaign must be a Campaign instance")
        document = self._json(campaign.to_dict(), "campaign")
        try:
            with self._connection() as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO bmc_campaigns (campaign_id, document)
                        VALUES (%s, %s::jsonb)
                        ON CONFLICT (campaign_id) DO UPDATE SET
                            document = EXCLUDED.document,
                            updated_at = CURRENT_TIMESTAMP
                        """,
                        (campaign.campaign_identification, document),
                    )
                    for task in campaign.tasks:
                        task_document = self._json(task.to_dict(), "task")
                        cursor.execute(
                            """
                            INSERT INTO bmc_tasks (task_id, campaign_id, status, document)
                            VALUES (%s, %s, %s, %s::jsonb)
                            ON CONFLICT (task_id) DO UPDATE SET
                                campaign_id = EXCLUDED.campaign_id,
                                status = EXCLUDED.status,
                                document = EXCLUDED.document,
                                updated_at = CURRENT_TIMESTAMP
                            """,
                            (task.task_identification, campaign.campaign_identification,
                             task.task_status.value, task_document),
                        )
        except Exception as exc:
            raise KnowledgeSourceError("Could not persist campaign") from exc

    def get_campaign(self, campaign_id: str) -> Optional[dict[str, Any]]:
        if not isinstance(campaign_id, str) or not campaign_id.strip():
            raise ValueError("campaign_id must be a non-empty string")
        try:
            with self._connection() as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT document FROM bmc_campaigns WHERE campaign_id = %s",
                        (campaign_id,),
                    )
                    row = cursor.fetchone()
            if row is None:
                return None
            document = row[0]
            return json.loads(document) if isinstance(document, str) else document
        except Exception as exc:
            raise KnowledgeSourceError("Could not read campaign") from exc

    def list_campaigns(self) -> list[dict[str, Any]]:
        try:
            with self._connection() as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT document FROM bmc_campaigns ORDER BY created_at, campaign_id"
                    )
                    rows = cursor.fetchall()
            return [
                json.loads(row[0]) if isinstance(row[0], str) else row[0]
                for row in rows
            ]
        except Exception as exc:
            raise KnowledgeSourceError("Could not list campaigns") from exc


    def list_entity_profiles(self, *, role: Optional[str] = None) -> list[dict[str, Any]]:
        """List explicitly persisted entity profiles, optionally filtered by role."""
        try:
            with self._connection() as connection:
                with connection.cursor() as cursor:
                    if role is None:
                        cursor.execute(
                            "SELECT entity_id, role, profile, updated_at "
                            "FROM bmc_entity_profiles ORDER BY updated_at DESC, entity_id"
                        )
                    else:
                        cursor.execute(
                            "SELECT entity_id, role, profile, updated_at "
                            "FROM bmc_entity_profiles WHERE role = %s "
                            "ORDER BY updated_at DESC, entity_id",
                            (role,),
                        )
                    rows = cursor.fetchall()
            result = []
            for row in rows:
                profile = json.loads(row[2]) if isinstance(row[2], str) else row[2]
                result.append({
                    "entity_id": row[0],
                    "role": row[1],
                    "profile": profile,
                    "updated_at": row[3],
                })
            return result
        except Exception as exc:
            raise KnowledgeSourceError("Could not list entity profiles") from exc
