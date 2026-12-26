"""Tests for BMC-O task and campaign metadata validation."""
from __future__ import annotations

import asyncio

import pytest
from fastapi import HTTPException

from src.services.bmc_o.task_orchestrator.service import TaskOrchestratorService


class FakeModule:
    module_version = 3

    def validate_parameters(self, value):
        return isinstance(value, dict) and set(value) == {"count"}


class FakeCapabilitySource:
    def get(self, module_id):
        return FakeModule() if module_id == "example.counter" else None


class FakeKnowledgeSource:
    def __init__(self):
        self.tasks = []
        self.campaigns = []

    def save_task(self, task):
        self.tasks.append(task)

    def save_campaign(self, campaign):
        self.campaigns.append(campaign)


class FakeKnowledgeService:
    def __init__(self, source):
        self.source = source


class FakeCapabilityService:
    def __init__(self):
        self.source = FakeCapabilitySource()


class FakeServices:
    def __init__(self):
        self.knowledge = FakeKnowledgeSource()
        self.entries = {
            "knowledge-source": FakeKnowledgeService(self.knowledge),
            "capability-source": FakeCapabilityService(),
        }

    def require(self, name, expected_type=None):
        return self.entries[name]


def make_service():
    service = object.__new__(TaskOrchestratorService)
    service.services = FakeServices()
    return service


def test_create_task_requires_exact_module_version_and_valid_parameters():
    service = make_service()
    task = asyncio.run(
        service.create_task({
            "module_identification": "example.counter",
            "module_version": 3,
            "operation_parameters": {"count": 4},
        })
    )
    assert task["module_identification"] == "example.counter"
    assert task["module_version"] == 3
    assert len(service.services.knowledge.tasks) == 1


@pytest.mark.parametrize(
    "payload",
    [
        {
            "module_identification": "example.counter",
            "module_version": 2,
            "operation_parameters": {"count": 4},
        },
        {
            "module_identification": "example.counter",
            "module_version": 3,
            "operation_parameters": {"unexpected": True},
        },
        {
            "module_identification": "missing.module",
            "module_version": 3,
            "operation_parameters": {"count": 4},
        },
    ],
)
def test_create_task_rejects_unknown_version_or_invalid_parameters(payload):
    service = make_service()
    with pytest.raises(HTTPException) as error:
        asyncio.run(service.create_task(payload))
    assert error.value.status_code == 422
    assert service.services.knowledge.tasks == []


def test_create_campaign_validates_and_persists_member_tasks():
    service = make_service()
    campaign = asyncio.run(
        service.create_campaign({
            "name": "batch-01",
            "description": "validation batch",
            "tasks": [
                {
                    "module_identification": "example.counter",
                    "module_version": 3,
                    "operation_parameters": {"count": 4},
                },
                {
                    "module_identification": "example.counter",
                    "module_version": 3,
                    "operation_parameters": {"count": 8},
                },
            ],
        })
    )
    assert len(campaign["tasks"]) == 2
    assert all(
        task["campaign_identification"] == campaign["campaign_identification"]
        for task in campaign["tasks"]
    )
    assert len(service.services.knowledge.campaigns) == 1
    assert len(service.services.knowledge.campaigns[0].tasks) == 2


def test_create_campaign_rejects_invalid_member_without_persisting():
    service = make_service()
    with pytest.raises(HTTPException) as error:
        asyncio.run(
            service.create_campaign({
                "name": "batch-invalid",
                "tasks": [
                    {
                        "module_identification": "example.counter",
                        "module_version": 99,
                        "operation_parameters": {"count": 4},
                    }
                ],
            })
        )
    assert error.value.status_code == 422
    assert service.services.knowledge.campaigns == []
