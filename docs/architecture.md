# Engineering harness architecture

The engineering harness manages work and evidence with repository files, one verification script, and a CI workflow that uses the same script. Agents can resume work from the task contract, the diff, and the recorded evidence. The [project context](PROJECT_CONTEXT.md) contains the proposed cluster architecture and its approved constraints.

The benchmark harness runs independently through its CLI. The initial experiment passes versioned JSON configuration into a bounded TCP loopback run and emits a versioned JSON result with metadata, verification status, and raw samples. Keep socket operations and timing inside the measurement module so later transports can be compared without a change to the agent workflow. Add a new interface when a second implementation needs it. Extend workload, placement, scheduling, and device metrics when an experiment needs them.

The planned wired extension will add explicit requester and responder node IDs, topology, run order, and repeat controls. Later experiment configurations can identify a dataset by digest and select communication, allocation, and scheduling strategies for the same workload. Tag CPU, RAM, disk, network, and thermal readings by node, unit, and collection interval. Keep unavailable metrics explicit. Compare repetitions against a named baseline with the same workload, parameters, devices, and conditions before deriving an automated regression gate.

## Sources of truth

| Information | Where to update it |
| --- | --- |
| User requirements, initial proposals, hypotheses, and open questions | [Project context](PROJECT_CONTEXT.md). Treat catalog data as reference and link later findings by ID. Record an explicit change to a user decision before implementing it. |
| Engineering decisions and rejected alternatives | [ADRs](decisions/). Record status, context, alternatives, decision, rationale, consequences, and evidence. Link a superseding ADR from its predecessor and preserve the original rationale. |
| Physical observations and missing capabilities | [Field inventory](hardware/inventory.md). Record observation method, conditions, and availability. |
| Priority, implementation status, dependencies, and blockers | [Backlog and task contracts](../tasks/). |
| Hypothesis, baseline, method, and validation criteria | [Experiment specifications](experiments/). Store executable parameters as versioned files in [`config/`](../config/) and link them from the experiment. |
| Verified observations and limitations | Raw artifacts under ignored `results/` or an approved archive. Track a concise record with the run ID, artifact locator and digest if available, provenance, check outcome, and interpretation. |

An approved requirement has explicit user backing. A proposal is an option awaiting evaluation or approval. A hypothesis is a testable prediction. A verified observation is bound to its method and environment. An open question stays open until a decision or recorded evidence resolves it. An unavailable observation carries its blocker. Use these distinctions when updating tasks, ADRs, and experiment records.

## Work cycle

1. Read the task and linked evidence. Inspect repository status, recent changes, and available tooling.
2. Bound the increment and record dependencies, risks, edge cases, acceptance criteria, and sufficient evidence to resume the task.
3. Implement the smallest useful change and add targeted checks for the relevant contracts and failure paths.
4. Run the automated gate. Review the diff against the task and project decisions. Check behavior and reproducibility through the normal entry point.
5. Record actual commands, outcomes, artifact locations, deviations, and blockers. Update the owning docs and close the task only when its acceptance criteria are satisfied.

Before handing off incomplete work, record the next runnable step and the last verified state in the task. Keep the backlog focused on the contracts and their dependencies.

## Cloud and local triage

Choose `Cloud`, `Local`, or `Split` when planning the task. Assign each acceptance check to the environment that can access its inputs and produce the required evidence.

| Execution | Assign work here when |
| --- | --- |
| `Cloud` | A shared revision and approved inputs are sufficient. Prefer Cloud for implementation, review, documentation, CI, and synthetic or loopback verification. Local execution can provide the same evidence when Cloud is unavailable. |
| `Local` | Work depends on unpublished changes, local-only files, or physical access. Use the local lab for device inventory, wiring and route checks, and real hardware measurements. The desktop may coordinate. The participating nodes run the measured workloads. |
| `Split` | Cloud can build and verify the portable work, and the local lab is needed for acceptance. Hand off the tested revision and configuration to the local agent. Either environment can analyze redacted results once they are available. |

Use GitHub from the environment with the required verified access for the authorized operation. The owner supplies secrets through the relevant service settings and authorizes physical operations or new access as needed. Record a missing permission as a blocker for the specific operation and continue independent work in scope.

Keep handoffs in the owning task. Record the exact revision and configuration, completed checks with evidence labels and locations, and the next command or observation with its target environment and any prerequisite. Close a split task after collecting the evidence required by all of its acceptance criteria.

## Verification gates

- **Functional checks.** Run `sh scripts/verify.sh`. Validate configuration, result format, failure handling, and the actual loopback path where sockets are available. CI requires the loopback test. A socket restriction on a local machine is recorded as a skip and live verification must come from an environment that permits it. Functional tests check echo integrity, samples, and result semantics. Timings carry no pass threshold.
- **Experiment.** Follow the linked specification, validate equivalence before interpreting timings, and retain raw samples. Record the evidence classification for each run. Synthetic fixtures, simulations, loopback, and physical wired runs answer different questions. Compare the same workload under comparable conditions, and report valid negative observations.
- **Lab.** Use physical inventory and verified wired routes, then run with actual access and authorization. Record missing directions and metrics with a reason. Prove requester and responder placement on the intended nodes and measure RTT on the requester with a monotonic clock. Keep the desktop out of measured work and transfer paths.
- **Review.** Confirm acceptance criteria, inspect the complete change including new files, and record how a claim is reproduced. After representative wired baselines exist, define any performance regression thresholds from their measured variability.

## Initial risks and gaps

| Risk or gap | How to resolve it |
| --- | --- |
| Catalog specifications and aggregate totals can differ from usable capacity. | Capture field inventory and measure limits before choosing quotas or weights. |
| Android runtime, thermal behavior, and USB link or charging support are unknown. | Check actual device conditions and show the wired path before counting its results. Record a tunnel separately from direct IP connectivity. |
| TCP loopback measures host scheduling and protocol overhead on one machine. | Use it to validate the harness. Establish a paired wired baseline with repeat runs before transport or topology choices. |
| LAN access and topology do not establish isolated traffic or a secure control plane. | Verify paths and exposure during the lab task. Define access controls before any remotely callable cluster operations. |
| The proposed Acer coordinator would be a single point of failure. | Review that proposal after network evidence exists and before depending on coordinator state. |
| A dirty or missing source revision limits reproducibility. | Record source state on every run and rerun material comparisons from a known revision. |
