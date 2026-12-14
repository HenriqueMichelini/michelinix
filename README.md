# michelinix

michelinix is an experiment in distributed computing. It measures when sharing compute, memory, and storage across two old laptops and an Android phone improves performance, and where communication costs outweigh the gains. A separate desktop administers the cluster.

We test current, performance-focused runtimes, transports, and resource-management strategies against reproducible baselines on the target hardware. We prioritize latency, tail latency, and throughput while tracking resource use and thermal behavior. A measured slowdown or compatibility limit is a valid result. [Technology evaluation criteria](docs/decisions/0002-technology-evaluation.md)

## Verify the harness

Use Python 3.11 or later, a POSIX shell, and Git for source provenance. Run from the repository root.

```sh
sh scripts/verify.sh
python3 -B -m benchmark_harness run --config config/loopback-tcp.json --output results/my-first-loopback.json
```

The experiment uses IPv4 loopback and compares persistent TCP against a new connection for each echo. Use a fresh output filename on each run. The CLI creates `results/` when needed. Keep artifacts you need to reproduce or share in a suitable archive.

## Repository map

| Path | Contents |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Agent entry point |
| [docs/PROJECT_CONTEXT.md](docs/PROJECT_CONTEXT.md) | Original context, approved constraints, and cluster proposals |
| [docs/architecture.md](docs/architecture.md) | Engineering harness, operating cycle, and quality gates |
| [docs/versioning.md](docs/versioning.md) | Commit messages and repository release tags |
| [docs/milestones.md](docs/milestones.md) and [docs/github-workflow.md](docs/github-workflow.md) | Milestone exit criteria and GitHub task tracking |
| [docs/codex-cloud.md](docs/codex-cloud.md) | Codex Cloud setup, GitHub access, and readiness checks |
| [docs/decisions/](docs/decisions/) | Engineering architecture decisions |
| [docs/hardware/](docs/hardware/) | Field inventory and wired-path readiness |
| [tasks/](tasks/) | Task contracts and prioritized backlog |
| [docs/experiments/](docs/experiments/) | Experiment specifications and methodology |
| [benchmark_harness/](benchmark_harness/) and [config/](config/) | Benchmark CLI and versioned configuration |
| [scripts/](scripts/), [tests/](tests/), and [workflow](.github/workflows/verify.yml) | Local and CI verification |
| `results/` and [docs/verification.md](docs/verification.md) | Ignored local artifacts and the tracked initial validation record |
