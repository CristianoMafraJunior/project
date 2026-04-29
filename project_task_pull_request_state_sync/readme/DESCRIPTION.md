Automatically synchronises the Pull Request state field on project tasks
by reading the GitHub PR page every 6 hours (configurable cron job).
No API token or external configuration required.

When a PR transitions to **Merged** the module:

1. Sets **PR State** → *Merged* on the task.
2. Sets the task **State** → *Done*.
3. Moves the task to the stage named **Done** (or **Concluído**) in its project,
   if one exists.

## Supported providers

- **GitHub** – `https://github.com/<owner>/<repo>/pull/<number>`

The module reads the public PR page HTML to detect the status
(`pullOpened`, `pullMerged`, `pullClosed`, `pullDraft`).
Only public repositories are supported.

## How it works

The scheduled action runs every 6 hours and searches for tasks that have
a GitHub PR URI and `PR State = Open`. For each task it fetches the PR
page and reads the `data-status` attribute from the state badge to
determine the current status.
