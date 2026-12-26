"""Focused persistence tests for BMC task and campaign records."""
from __future__ import annotations

from src.knowledge_source import KnowledgeSource, KnowledgeSourceConfig
from src.types import Campaign, Task


class Cursor:
    def __init__(self):
        self.calls = []
        self.rows = []
        self.one = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, query, params=None):
        self.calls.append((query, params))

    def fetchone(self):
        return self.one

    def fetchall(self):
        return self.rows


class Connection:
    def __init__(self, cursor):
        self._cursor = cursor

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def cursor(self):
        return self._cursor


def make_source():
    cursor = Cursor()
    config = KnowledgeSourceConfig("db.example", 5432, "bmc", "bmc", "secret")
    return KnowledgeSource(config, connect=lambda **kwargs: Connection(cursor)), cursor


def test_task_persistence_uses_parameterized_upsert():
    source, cursor = make_source()
    task = Task.create("module.example", 1, {"value": 5})
    source.save_task(task)
    query, params = cursor.calls[0]
    assert "INSERT INTO bmc_tasks" in query
    assert params[0] == task.task_identification
    assert '"module_identification":"module.example"' in params[3]


def test_campaign_persistence_includes_member_tasks():
    source, cursor = make_source()
    campaign = Campaign.create("campaign-a", "test")
    campaign.add_task(Task.create("module.example", 1, {"value": 5}))
    source.save_campaign(campaign)
    assert len(cursor.calls) == 2
    assert "INSERT INTO bmc_campaigns" in cursor.calls[0][0]
    assert "INSERT INTO bmc_tasks" in cursor.calls[1][0]


def test_get_task_returns_persisted_json_document():
    source, cursor = make_source()
    cursor.one = ({"task_identification": "task-1"},)
    assert source.get_task("task-1") == {"task_identification": "task-1"}
    assert cursor.calls[0][1] == ("task-1",)


def test_list_tasks_can_filter_by_campaign():
    source, cursor = make_source()
    cursor.rows = [({"task_identification": "task-1"},)]
    result = source.list_tasks(campaign_id="campaign-1")
    assert result == [{"task_identification": "task-1"}]
    assert cursor.calls[0][1] == ("campaign-1",)


def test_list_entity_profiles_can_filter_server_role():
    source, cursor = make_source()
    cursor.rows = [("server-1", "SERVER", {"hostname": "node-a"}, "now")]
    result = source.list_entity_profiles(role="SERVER")
    assert result[0]["entity_id"] == "server-1"
    assert cursor.calls[0][1] == ("SERVER",)
