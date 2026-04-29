# Copyright 2026 - Cristiano Mafra Junior
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl-3.0).
import re

import requests

from odoo import models

_GITHUB_PR_RE = re.compile(r"https?://github\.com/[^/]+/[^/]+/pull/\d+", re.IGNORECASE)

_PR_STATUS_RE = re.compile(r'data-status="pull(\w+)"')

_STATUS_MAP = {
    "Opened": "open",
    "Merged": "merged",
    "Closed": "closed",
    "Draft": "draft",
}

_SCRAPE_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}


class ProjectTask(models.Model):
    _inherit = "project.task"

    def _cron_sync_pr_states(self):
        tasks = self.search([("pr_uri", "!=", False), ("pr_state", "=", "open")])
        for task in tasks:
            if not _GITHUB_PR_RE.match(task.pr_uri or ""):
                continue
            new_state = self._fetch_pr_state_from_html(task.pr_uri)
            if new_state and new_state != task.pr_state:
                task.pr_state = new_state
                if new_state == "merged":
                    task._auto_close_task()

    def _fetch_pr_state_from_html(self, pr_url):
        resp = requests.get(pr_url, headers=_SCRAPE_HEADERS, timeout=15)
        resp.raise_for_status()
        m = _PR_STATUS_RE.search(resp.text)
        if not m:
            return None
        return _STATUS_MAP.get(m.group(1))

    def _auto_close_task(self):
        self.ensure_one()
        self.state = "1_done"
        if not self.project_id:
            return
        done_stage = (
            self.env["project.task.type"]
            .with_context(lang="en_US")
            .search(
                [("project_ids", "in", self.project_id.ids), ("name", "=", "Done")],
                limit=1,
            )
        )
        if not done_stage:
            done_stage = self.env["project.task.type"].search(
                [
                    ("project_ids", "in", self.project_id.ids),
                    ("name", "=", "Concluído"),
                ],
                limit=1,
            )
        if done_stage:
            self.stage_id = done_stage
