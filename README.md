# michelinix

michelinix is an experiment in distributed computing. It measures when sharing compute, memory, and storage across two old laptops and an Android phone improves performance, and where communication costs outweigh the gains. A separate desktop administers the cluster.

We test current, performance-focused runtimes, transports, and resource-management strategies against reproducible baselines on the target hardware. We prioritize latency, tail latency, and throughput while tracking resource use and thermal behavior. A measured slowdown or compatibility limit is a valid result. [Technology evaluation criteria](docs/decisions/0002-technology-evaluation.md)

## Verify the harness

Run from the root of a Git checkout with a POSIX shell and Python 3.11 or later. Keep scratch in the workspace.

```sh
sh scripts/verify.sh
python3 -B -m benchmark_harness run --config config/loopback-tcp.json --output results/my-first-loopback.json
```

The [loopback experiment](docs/experiments/EXP-001.md) explains how to read the result. Use a fresh output filename on each run.

## Project records

- [Project context](docs/PROJECT_CONTEXT.md), [decisions](docs/decisions/), and [field inventory](docs/hardware/inventory.md)
- [Backlog](tasks/README.md), [milestones](docs/milestones.md), and [GitHub workflow](docs/github-workflow.md)
- [Experiment specifications](docs/experiments/) and [initial verification record](docs/verification.md)
- [Codex Cloud setup](docs/codex-cloud.md) and [release policy](docs/versioning.md)
