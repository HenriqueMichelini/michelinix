# ADR 0002 — Evaluate current technologies against measured baselines

**Status** Accepted research direction.

## Context

michelinix is an experiment in how much performance a wired cluster of two older laptops and an Android phone can deliver. The devices have different resource limits. A candidate's usefulness depends on the workload, the path between devices, and what each node can run.

## Decision

- Give promising performance-focused technologies priority in the test queue. For each workload, look for the newest candidate versions that the intended nodes can run. Include preview builds when a specific feature or optimization gives us a testable hypothesis and the exact build can be pinned.
- Compare each candidate against a named baseline using equivalent work and verified outputs. Pin versions or commits, build flags, and configuration. Record node IDs, topology, warmups, repeat order, and operating conditions.
- Choose metrics before collecting data. For communication, start with median and tail latency, jitter, and throughput. Record per-node CPU and RAM cost, and include disk, network, power, and thermal observations where relevant and measurable.
- Test on the intended nodes before making cluster performance claims. Record unsupported hardware, permission limits, blocked measurements, and valid negative results alongside improvements. Keep the desktop outside measured workloads and keep inter-node traffic wired.

## Rationale and consequences

Testing only established tools would reduce setup work and narrow the research. Testing the newest release without a baseline would leave any observed change hard to attribute. Versioned, comparable trials let us investigate new ideas and measure the cost they impose on each device. Record any decision to adopt a technology in its own ADR with links to the supporting experiment.

[Project context](../PROJECT_CONTEXT.md#9-candidate-technologies-and-limits) · [Local harness decision](0001-local-harness.md) · [Wired latency PoC](../experiments/EXP-002.md)
