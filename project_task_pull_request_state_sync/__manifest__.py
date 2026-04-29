# Copyright 2026 - Cristiano Mafra Junior
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl-3.0).
{
    "name": "Project Task Pull Request State Sync",
    "summary": "Automatically sync GitHub Pull Request state to project tasks",
    "version": "18.0.1.0.0",
    "category": "Project Management",
    "website": "https://github.com/OCA/project",
    "author": "Cristiano Mafra Junior, Odoo Community Association (OCA)",
    "license": "AGPL-3",
    "depends": [
        "project_task_pull_request_state",
    ],
    "data": [
        "data/ir_cron.xml",
    ],
}
