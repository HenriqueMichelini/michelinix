# GitHub workflow

Use the [GitHub repository](https://github.com/HenriqueMichelini/michelinix) for code and project documentation. Use GitHub Issues for work contracts, the [michelinix project board](https://github.com/users/HenriqueMichelini/projects/2/views/1) for progress, repository milestones for outcomes, pull requests for review, Actions for CI, and GitHub Releases for tagged project releases.

## Task board

| Status | Meaning |
| --- | --- |
| `TODO` | Work is queued with scope, dependencies, acceptance criteria, and expected evidence. |
| `DOING` | Work is in progress. Record the next step in the issue if the task is interrupted. |
| `BLOCKED` | A specific prerequisite prevents progress. Record that prerequisite in the issue. |
| `DONE` | Acceptance criteria have been checked and closure evidence is linked. Close the issue. |

An issue owns the task contract and closure evidence. The board owns progress status. Each [milestone](milestones.md) owns its exit criteria. Link pull requests and redacted experiment evidence from the relevant issues. The [foundation decision](decisions/0001-local-harness.md) records where evidence lives.

## Initial migration

The private board has a draft card for each current task. Each card points to its full [local task contract](../tasks/README.md), which owns status and evidence until the Issue migration is verified. When moving a draft to a repository Issue, retain the task ID, carry over the acceptance criteria and evidence, and link the corresponding milestone. Verify the board, Issue links, and milestones before switching the backlog to GitHub as the source of truth.
