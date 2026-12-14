# Task backlog

Pick the highest-priority task whose dependencies are satisfied and whose scope is authorized. The individual task files own status and closure evidence until the [GitHub migration](../docs/github-workflow.md#initial-migration) is verified. The [agreed milestones](../docs/milestones.md) group the work by outcomes.

| Priority | Task |
| --- | --- |
| 1 | [ENG-000 — Establish the engineering harness](ENG-000.md) |
| 2 | [ENG-001 — Record field inventory and wired readiness](ENG-001.md) |
| 3 | [ENG-002 — Measure the first wired RTT baseline](ENG-002.md) |
| 4 | [ENG-003 — Characterize the reachable node pairs and local resources](ENG-003.md) |
| 5 | [ENG-004 — Verify a partitioned compute workload](ENG-004.md) |

Use the [task template](TEMPLATE.md) and the next unused `ENG-NNN` identifier. Link related tasks, decisions and experiments by ID. Use `planned` for queued work, `in_progress` for active work, `blocked` when a missing prerequisite prevents a task from progressing, and `done` after reviewing the acceptance criteria and linking the evidence. Keep the blocking reason or the current stopping point in the task so another session can resume it.
