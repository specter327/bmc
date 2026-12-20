import unittest

from src.types import Campaign, Task, TaskStatus


class TaskTests(unittest.TestCase):
    def test_create_generates_uuidv7_and_keeps_exact_module_version(self):
        task = Task.create("module.example", 3, {"value": 1})
        self.assertEqual(task.task_identification.split("-")[2][0], "7")
        self.assertEqual(task.module_version, 3)
        self.assertIsNone(task.campaign_identification)

    def test_task_round_trip(self):
        task = Task.create("module.example", 1, {"value": "input"})
        self.assertEqual(Task.from_dict(task.to_dict()), task)
        self.assertEqual(Task.from_json(task.to_json()), task)

    def test_task_requires_module_version(self):
        with self.assertRaises(ValueError):
            Task.from_dict({
                "task_identification": "task-1",
                "module_identification": "module.example",
                "operation_parameters": {},
            })

    def test_task_rejects_non_positive_or_boolean_module_version(self):
        for version in (0, -1, True, 1.5):
            with self.subTest(version=version):
                with self.assertRaises(ValueError):
                    Task.create("module.example", version, {})

    def test_task_state_transitions(self):
        task = Task.create("module.example", 1, {})
        self.assertTrue(task.set_executing())
        self.assertFalse(task.set_executing())
        self.assertTrue(task.set_finished({"ok": True}))
        self.assertEqual(task.task_status, TaskStatus.FINISHED)
        self.assertFalse(task.set_failed("too late"))

    def test_task_failure_transition(self):
        task = Task.create("module.example", 1, {})
        task.set_executing()
        self.assertTrue(task.set_failed("execution error"))
        self.assertEqual(task.task_status, TaskStatus.FAILED)
        self.assertEqual(task.error, "execution error")


class CampaignTests(unittest.TestCase):
    def test_create_generates_uuidv7(self):
        campaign = Campaign.create("Campaign", "Description")
        self.assertEqual(campaign.campaign_identification.split("-")[2][0], "7")
        self.assertEqual(campaign.tasks, [])

    def test_add_task_links_task_to_campaign(self):
        campaign = Campaign.create("Campaign", "Description")
        task = Task.create("module.example", 1, {})
        campaign.add_task(task)
        self.assertEqual(task.campaign_identification, campaign.campaign_identification)
        self.assertEqual(campaign.tasks, [task])

    def test_campaign_round_trip(self):
        campaign = Campaign.create("Campaign", "Description")
        campaign.add_task(Task.create("module.example", 1, {"x": 2}))
        self.assertEqual(Campaign.from_dict(campaign.to_dict()), campaign)
        self.assertEqual(Campaign.from_json(campaign.to_json()), campaign)

    def test_campaign_rejects_task_linked_to_another_campaign(self):
        campaign = Campaign.create("Campaign", "Description")
        task = Task.create("module.example", 1, {}, campaign_identification="another-campaign")
        with self.assertRaises(ValueError):
            campaign.add_task(task)

    def test_campaign_rejects_duplicate_task(self):
        campaign = Campaign.create("Campaign", "Description")
        task = Task.create("module.example", 1, {})
        campaign.add_task(task)
        with self.assertRaises(ValueError):
            campaign.add_task(task)

    def test_campaign_deserialization_requires_consistent_relationship(self):
        campaign = Campaign.create("Campaign", "Description")
        data = campaign.to_dict()
        data["tasks"] = [Task.create("module.example", 1, {}).to_dict()]
        with self.assertRaises(ValueError):
            Campaign.from_dict(data)


if __name__ == "__main__":
    unittest.main()
