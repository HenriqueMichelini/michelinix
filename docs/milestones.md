# Project milestones

Each milestone closes with evidence. A reproducible slowdown, compatibility limit, or failed hypothesis is a valid experimental result. The [GitHub milestones](https://github.com/HenriqueMichelini/michelinix/milestones) own exit criteria and current status. See the [original roadmap](PROJECT_CONTEXT.md#10-proposed-roadmap-and-exit-criteria) for the detailed research phases and the [GitHub workflow](github-workflow.md) for tracking tasks.

| Milestone | Initial work |
| --- | --- |
| [Engineering harness](https://github.com/HenriqueMichelini/michelinix/milestone/1) | [ENG-000](../tasks/ENG-000.md) · [Local verification](verification.md) |
| [Hardware readiness](https://github.com/HenriqueMichelini/michelinix/milestone/2) | [ENG-001](../tasks/ENG-001.md) |
| [Physical baselines](https://github.com/HenriqueMichelini/michelinix/milestone/3) | [ENG-002](../tasks/ENG-002.md), [ENG-003](../tasks/ENG-003.md) |
| [Distributed compute](https://github.com/HenriqueMichelini/michelinix/milestone/4) | [ENG-004](../tasks/ENG-004.md) |
| [Distributed memory and storage](https://github.com/HenriqueMichelini/michelinix/milestone/5) | Roadmap phases E5 and E6 |
| [Integrated experiment](https://github.com/HenriqueMichelini/michelinix/milestone/6) | Roadmap phase E7 |

The integrated experiment is the release gate for `v1.0.0`. Reproduce a workload that uses CPU, RAM and storage across all three nodes with the desktop off, and compare it with the best eligible single-node run. Earlier feature and fix tags follow the [versioning standard](versioning.md).
