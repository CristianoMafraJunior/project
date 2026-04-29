# Copyright 2026 - Cristiano Mafra Junior
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl-3.0).
from unittest.mock import MagicMock, patch

import requests

from odoo.tests.common import TransactionCase

_PATCH = (
    "odoo.addons.project_task_pull_request_state_sync"
    ".models.project_task.requests.get"
)


class TestProjectTaskPullRequestStateSync(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))

        cls.stage_progress = cls.env["project.task.type"].create(
            {"name": "In Progress"}
        )
        cls.stage_done = cls.env["project.task.type"].create({"name": "Done"})

        cls.project = cls.env["project.project"].create(
            {
                "name": "Sync Test Project",
                "type_ids": [
                    (4, cls.stage_progress.id),
                    (4, cls.stage_done.id),
                ],
            }
        )

        cls.task = cls.env["project.task"].create(
            {
                "name": "Sync Test Task",
                "project_id": cls.project.id,
                "pr_uri": "https://github.com/OCA/project/pull/123",
                "pr_state": "open",
            }
        )

    def _mock_response(self, html):
        resp = MagicMock()
        resp.text = html
        resp.raise_for_status.return_value = None
        return resp

    def _html(self, status):
        return f'<span data-status="pull{status}">...</span>'

    def test_fetch_pr_state_opened(self):
        with patch(_PATCH, return_value=self._mock_response(self._html("Opened"))):
            state = self.task._fetch_pr_state_from_html(self.task.pr_uri)
        self.assertEqual(state, "open")

    def test_fetch_pr_state_merged(self):
        with patch(_PATCH, return_value=self._mock_response(self._html("Merged"))):
            state = self.task._fetch_pr_state_from_html(self.task.pr_uri)
        self.assertEqual(state, "merged")

    def test_fetch_pr_state_closed(self):
        with patch(_PATCH, return_value=self._mock_response(self._html("Closed"))):
            state = self.task._fetch_pr_state_from_html(self.task.pr_uri)
        self.assertEqual(state, "closed")

    def test_fetch_pr_state_draft(self):
        with patch(_PATCH, return_value=self._mock_response(self._html("Draft"))):
            state = self.task._fetch_pr_state_from_html(self.task.pr_uri)
        self.assertEqual(state, "draft")

    def test_fetch_pr_state_no_status_in_html(self):
        with patch(_PATCH, return_value=self._mock_response("<div>no status</div>")):
            state = self.task._fetch_pr_state_from_html(self.task.pr_uri)
        self.assertIsNone(state)

    def test_fetch_pr_state_request_error(self):
        with patch(_PATCH, side_effect=requests.RequestException("timeout")):
            with self.assertRaises(requests.RequestException):
                self.task._fetch_pr_state_from_html(self.task.pr_uri)

    def test_cron_updates_pr_state_to_merged_and_closes_task(self):
        with patch(_PATCH, return_value=self._mock_response(self._html("Merged"))):
            self.env["project.task"]._cron_sync_pr_states()
        self.assertEqual(self.task.pr_state, "merged")
        self.assertEqual(self.task.state, "1_done")
        self.assertEqual(self.task.stage_id, self.stage_done)

    def test_cron_updates_pr_state_to_closed(self):
        with patch(_PATCH, return_value=self._mock_response(self._html("Closed"))):
            self.env["project.task"]._cron_sync_pr_states()
        self.assertEqual(self.task.pr_state, "closed")

    def test_cron_skips_non_github_url(self):
        task = self.env["project.task"].create(
            {
                "name": "GitLab Task",
                "project_id": self.project.id,
                "pr_uri": "https://gitlab.com/owner/repo/merge_requests/1",
                "pr_state": "open",
            }
        )
        with patch(_PATCH, return_value=self._mock_response(self._html("Merged"))):
            self.env["project.task"]._cron_sync_pr_states()
        self.assertEqual(task.pr_state, "open")

    def test_cron_ignores_non_open_tasks(self):
        self.task.pr_state = "merged"
        found = self.env["project.task"].search(
            [
                ("id", "=", self.task.id),
                ("pr_uri", "!=", False),
                ("pr_state", "=", "open"),
            ]
        )
        self.assertFalse(found)

    def test_auto_close_task_sets_done_state(self):
        self.task._auto_close_task()
        self.assertEqual(self.task.state, "1_done")

    def test_auto_close_task_moves_to_done_stage(self):
        self.task.stage_id = self.stage_progress
        self.task._auto_close_task()
        self.assertEqual(self.task.stage_id, self.stage_done)

    def test_auto_close_task_without_project(self):
        task = self.env["project.task"].create(
            {
                "name": "Orphan Task",
                "pr_uri": "https://github.com/OCA/project/pull/999",
            }
        )
        task._auto_close_task()
        self.assertEqual(task.state, "1_done")
