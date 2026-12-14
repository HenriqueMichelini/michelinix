# Agent instructions

Start with [the backlog](tasks/README.md), then read the task contract and its linked context. Read [the project context](docs/PROJECT_CONTEXT.md) in full before making architectural decisions. The [engineering harness](docs/architecture.md) explains the evidence model, verification gates, and handoff.

- Inspect the worktree and preserve existing changes. Establish the task ID, constraints, and acceptance criteria before implementation.
- Assign work to Cloud, Local, or Split using the [triage rule](docs/architecture.md#cloud-and-local-triage).
- Keep increments small. Preserve the user decisions in the project context and record new architectural decisions under [decisions](docs/decisions/).
- When evaluating technology, use the project's [technology evaluation criteria](docs/decisions/0002-technology-evaluation.md).
- Run `sh scripts/verify.sh`, review the diff, and attach evidence and blockers to the task before updating its status.
- Keep the desktop outside the resource pool and inter-node data paths wired. Get explicit authorization for physical operations, purchases, destructive changes, exposure of services, or invasive device changes.
- Keep credentials, private device identifiers, and raw results out of Git. Follow the session's `RTK.md` when supplied.
- Never use `/tmp`. Keep scratch files in the workspace because system cleanup can interrupt active runs.
- Follow the [versioning standard](docs/versioning.md) for commit messages and release tags.
- Follow the [GitHub workflow](docs/github-workflow.md) for issues, milestones, project status, and review.
- For Codex Cloud setup and readiness checks, see [Codex Cloud](docs/codex-cloud.md).
- Use the GitHub CLI (`gh`) for GitHub repository operations.
