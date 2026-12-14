# ADR 0001 — Start with a repository-local harness

**Status** Active for the engineering foundation (ENG-000).

## Context

The initial repository has project context and requirements, and physical-device access is unverified. Agents need work contracts, repeatable checks, and experimental evidence that survives a handoff.

## Decision

Keep task contracts, decisions, experiment specifications, and validation records in Git. Run automated checks through one shell script. Use Python 3.11+ and its standard library for a bounded loopback TCP benchmark with versioned JSON input and output. Store raw runs outside Git, linked from the relevant tracked record when needed.

## Alternatives considered

- A Java 21 / Gradle benchmark could leverage the candidate runtime stack in [P-003](../PROJECT_CONTEXT.md#2-decision-and-status-log). A separate Python tool provides socket timing, JSON, and tests with the interpreter and standard library alone. Evaluate Java, native tools, and Android support during wired experiments.
- An external issue tracker or database can serve a larger team. Versioned Markdown lets an agent inspect and maintain the work and its evidence from one checkout.
- A remotely callable benchmark needs lab access, topology, and device verification. Loopback gives the first stage a repeatable check of the measurement and reporting path.

## Consequences

Python is a dependency for the engineering harness. JSON consumers must check the schema version, and the raw artifacts need separate retention when results matter. Loopback evidence exercises the initial workflow and leaves transport, runtime, device support, and cluster architecture open.

See the [task contract](../../tasks/ENG-000.md), [experiment](../experiments/EXP-001.md), and [verification record](../verification.md).
