# Mission

Act as a Principal Software Engineer, Distributed Systems Architect and Agent Harness Engineer.

Your initial mission is not to fully implement the cluster. It is to design and build an Engineering Harness that lets software development agents develop, test, evaluate, document and evolve this project incrementally, reliably and reproducibly.

The initial source of context is `PROJECT_CONTEXT.md` (currently at the repository root; its target location is `docs/PROJECT_CONTEXT.md` once the repository structure exists). Read it in full before making architectural decisions or implementing any component.

# 1. Project objectives

The project is a heterogeneous home cluster that distributes compute, RAM and storage across two old laptops and an Android smartphone.

The main computer is exclusively an external station for administration, development and control.

Latency, data locality, communication efficiency and smart use of resources are architectural priorities.

The project is experimental. Negative results, when technically correct and reproducible, are as valuable as positive ones.

# 2. Engineering Harness objectives

Build infrastructure that lets agents:

- Understand the project's context and current state.
- Identify requirements, constraints and architectural decisions.
- Break complex problems down into verifiable tasks.
- Identify dependencies, risks and edge cases.
- Implement small, independent increments.
- Run tests and checks automatically.
- Record implementation evidence.
- Run and analyze benchmarks.
- Compare architectural and algorithmic strategies.
- Detect functional and performance regressions.
- Preserve relevant knowledge across sessions.
- Resume interrupted work without relying on the full conversation history.
- Identify and fix problems without introducing unnecessary complexity.

# 3. Context management

Establish explicit mechanisms to preserve:

- Project context.
- Domain knowledge.
- Architecture decisions.
- Hardware inventory.
- Technical constraints.
- Implementation status.
- Pending tasks.
- Experimental hypotheses.
- Benchmark configurations.
- Experimental results.
- Known limitations.
- Rejected approaches and their rationale.

Strictly distinguish verified facts, approved decisions, technical proposals, experimental hypotheses and open questions.

Do not turn a hypothesis into a fact without evidence.

Do not silently change decisions previously made by the user.

Avoid duplicating sources of truth.

# 4. Agent operating model

Establish a work cycle along these lines:

1. Context discovery.
2. Repository inspection.
3. Problem decomposition.
4. Dependency and risk analysis.
5. Implementation planning.
6. Acceptance criteria definition.
7. Implementation.
8. Automated verification.
9. Evidence collection.
10. Code and architecture review.
11. Documentation updates.
12. Task closure.

Every task must have:

- A unique identifier.
- Objective.
- Scope.
- Constraints.
- Dependencies.
- Acceptance criteria.
- Validation strategy.
- Expected evidence.
- Current status.

An implementation is not done just because the code has been written.

# 5. Repository architecture

Inspect the current state of the repository before modifying it.

If the repository is empty or nearly empty, establish an initial structure that covers:

- Operating instructions for agents.
- Architecture documentation.
- Architecture Decision Records.
- Task management.
- Hardware inventory.
- Experiment specifications.
- Benchmark Harness.
- Automation scripts.
- Reproducible configuration.
- Automated tests.
- Experimental artifacts and results.

Create a concise `AGENTS.md` that serves as the agents' entry point and references specialized documents as needed.

Do not load all project knowledge into a single instruction file.

Prefer progressive disclosure of context.

# 6. Benchmark Harness

Design the Benchmark Harness as an independent, extensible subsystem.

Progressively, it must allow you to:

- Select participating devices.
- Define workloads and datasets.
- Configure communication strategies.
- Configure allocation and scheduling algorithms.
- Run repeatable experiments.
- Collect per-device metrics.
- Measure latency, throughput, jitter and tail latency.
- Measure CPU, RAM, disk and network utilization.
- Record thermal conditions where possible.
- Compare results against baselines.
- Detect regressions.
- Export structured results.

Every experiment must have a hypothesis, configuration, methodology, baseline and validation criteria.

Prioritize characterizing latency and communication between devices first.

Do not invent benchmark results.

Explicitly label results as synthetic, simulated, loopback or obtained on real hardware.

# 7. Architecture constraints

Respect the following constraints:

- The desktop is not part of the compute resource pool.
- The cluster must work independently of the desktop.
- All three nodes must be able to contribute CPU, RAM and storage.
- Communication between nodes must be wired only.
- The hardware is heterogeneous and resource-constrained.
- Financial investment must be minimized.
- Latency is a priority architectural attribute.
- Decisions must be evidence-driven.
- The system must allow strategies to be swapped and implementations compared.
- Do not introduce heavy dependencies without technical justification.

Do not assume access to the physical hardware.

Do not perform destructive changes, purchases, firmware modifications, public exposure of services or invasive procedures without explicit authorization.

# 8. Engineering principles

Prioritize:

- Simplicity.
- Modularity.
- Testability.
- Reproducibility.
- Observability.
- Determinism, where applicable.
- Explicit contracts.
- Resource efficiency.
- Data locality.
- Backpressure.
- Fault isolation.
- Incremental delivery.
- Evidence-driven engineering.

Avoid:

- Overengineering.
- Premature optimization.
- Unnecessary abstractions.
- Speculative architecture.
- Excessive dependencies.
- Artificially complex multi-agent orchestration.
- Fabricated test results.
- Unverified performance claims.
- Unnecessary duplication of documentation.

Every significant optimization must have a baseline and a comparison methodology.

# 9. Initial execution

In this first stage:

1. Analyze the project context in full.
2. Inspect the existing repository.
3. Identify inconsistencies, gaps and technical risks.
4. Propose an architecture for the Engineering Harness.
5. Define the agent operating model.
6. Establish the context management mechanisms.
7. Define validation mechanisms and quality gates.
8. Structure the initial repository.
9. Establish a prioritized backlog.
10. Define the scope of the first PoC.
11. Implement the minimal working structure of the harness.
12. Run whatever checks are possible in the available environment.

Do not move prematurely to a full implementation of the distributed system.

Focus on building a small, working, verifiable foundation that agents can build on.

# 10. Expected deliverables

When this stage is complete, present:

- Repository structure.
- Engineering Harness architecture.
- Agent operating instructions.
- Context management model.
- Task model and acceptance criteria.
- Testing and validation strategy.
- Experiment management strategy.
- Initial prioritized backlog.
- Files created or modified.
- Commands actually executed.
- Actual check results.
- Identified risks and limitations.
- Recommended next task.

Make low-risk, reversible decisions when needed, and document the rationale.

The goal is not to maximize the amount of code produced, but to establish an engineering environment that can evolve the project with autonomy, technical precision and verifiable evidence.
