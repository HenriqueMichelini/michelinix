# Agent text inventory

Baseline `9f516716708605247324cc4d4d5cf7dd3206496b0bc8ba3b449b2bbda9742d32`. Byte counts are Git blob sizes at that revision. The audit covers tracked prose and checks the checkout for untracked instruction and skill files. It found 21 Markdown files totaling 94,199 bytes. `AGENTS.md` was the only repository file with an instruction-discovery name. There was no repository `SKILL.md`, `RTK.md`, Cursor rule file, or other agent configuration prose. Session instructions and host-installed skills are outside the repository. The 1,086-byte `LICENSE` is legal text. CI, shell scripts, configuration, and Python implementation and tests already operate as code.

| Baseline file | Bytes | Role |
| --- | ---: | --- |
| `AGENTS.md` | 1,761 | Automatically loaded agent instructions |
| `README.md` | 2,535 | Human entry point and optional navigation |
| `docs/PROJECT_CONTEXT.md` | 40,181 | Dated record of user decisions, proposals, hypotheses, and references |
| `docs/architecture.md` | 8,247 | Agent workflow and evidence guidance |
| `docs/codex-cloud.md` | 5,337 | Environment setup runbook and onboarding evidence |
| `docs/decisions/0001-local-harness.md` | 1,814 | Accepted architecture decision and rationale |
| `docs/decisions/0002-technology-evaluation.md` | 2,044 | Accepted research direction and rationale |
| `docs/experiments/EXP-001.md` | 3,022 | Loopback experiment hypothesis and method |
| `docs/experiments/EXP-002.md` | 3,241 | Planned wired experiment hypothesis and method |
| `docs/github-workflow.md` | 1,818 | GitHub workflow and migration record |
| `docs/hardware/inventory.md` | 3,395 | Field evidence and intake guidance |
| `docs/milestones.md` | 1,583 | Task-to-milestone map and release gate |
| `docs/verification.md` | 4,933 | Historical verification and artifact provenance |
| `docs/versioning.md` | 1,246 | Commit and release rules |
| `tasks/ENG-000.md` | 2,130 | Closed foundation contract and evidence |
| `tasks/ENG-001.md` | 1,920 | Blocked field-survey contract |
| `tasks/ENG-002.md` | 2,627 | Planned first wired baseline contract |
| `tasks/ENG-003.md` | 2,079 | Planned wired and local capacity contract |
| `tasks/ENG-004.md` | 1,961 | Planned partitioned compute contract |
| `tasks/README.md` | 1,192 | Local backlog and lifecycle guidance |
| `tasks/TEMPLATE.md` | 1,133 | Task contract template |

## Claim classification

**R** restates executable behavior or configuration already present in the baseline. Remove from agent guidance. **E** has a mechanically testable part. Enforce it through the owning feature or repository check and remove the duplicate guidance once the check exists. Where a producer or an authorized remote integration is still pending, E identifies a later enforcement point. **J** depends on judgment, real-world evidence, authority, or recorded project intent. A J label alone does not warrant prompt space. Historical observations and active task contracts can remain available on demand. Line numbers refer to the original blobs. Related claims share a row where they have the same disposition. Headings and table syntax carry no separate claim.

## Executable replacements

| Claims moved into checks | Owner |
| --- | --- |
| Task and backlog IDs, metadata, required sections, dependency links and cycles, closure evidence links, ADR headers, and repository-relative Markdown links | [Repository linter](../scripts/repo_lint.py) and [fixtures](../tests/test_repo_lint.py) |
| Raw artifacts in the Git index, recognizable private material, and literal system scratch paths in executable sources | [Repository linter](../scripts/repo_lint.py) and [fixtures](../tests/test_repo_lint.py) |
| Commit subject shape for the CI event range and release tag agreement with the runner | [GitHub verification workflow](../.github/workflows/verify.yml) and [repository linter](../scripts/repo_lint.py) |
| EXP-001 report shape, raw and partial evidence, publication conflicts, and single-sample jitter | [CLI contract tests](../tests/test_benchmark_cli.py) |
| Initial EXP-002 workload and alternating paired repetition order | [Wired trial plan](../config/wired-tcp-plan.json) and [plan tests](../tests/test_wired_tcp_plan.py) |

Future E items remain with the unimplemented producer or its task contract. Examples include proof of wired routing, a field-data collector, distributed recovery, and an authorized GitHub Projects migration. The linter checks syntax, link presence, and recognizable patterns. Evidence quality, completeness of redaction, and physical or service authorization require review.

### AGENTS.md

| Lines | R | E | J |
| --- | --- | --- | --- |
| 3 | | Relative links from the entry point resolve | Selecting the backlog contract and linked evidence, and determining when an architectural decision needs the original context |
| 5–8 | | Required task metadata and execution enum, ADR path and link structure | Preserving other work, bounding an increment, choosing Cloud or Local, preserving user decisions, and deciding whether a candidate deserves measurement |
| 9 | Shared verification entry point | Required closure evidence and CI gate | Reviewing the diff, judging evidence sufficiency, and recording the actual blocker |
| 10 | | Known participant roles, wired transport metadata, and future desktop-independence probes | Physical routes, device safety, and explicit approval for hardware, purchases, destructive changes, service exposure, or invasive changes |
| 11–12 | Ignored default raw-results directory | Tracked raw paths, recognizable sensitive values and executable scratch paths | Context-specific redaction, an external RTK instruction, and the live session's scratch boundary |
| 13–16 | | Commit and tag syntax, release/runner version agreement, executable preflight prerequisites and read probes | Choosing a version increment, authorizing GitHub operations and hosted access, sequencing migration, and choosing tools for authorized external work |

### README.md

| Lines | R | E | J |
| --- | --- | --- | --- |
| 3–5 | | | Project purpose, desktop role, comparison priorities, and validity of a measured slowdown or compatibility limit |
| 9–16 | Runtime and checkout prerequisites, shell/CLI invocation, loopback strategies, arguments, fresh-output behavior, and output directory creation | | Human quick-start and separate retention of artifacts needed later |
| 22–34 | Code, config, checks, and raw-results paths restate the tree, CI and ignore rules | Relative navigation links | Human navigation to the governing records |

### docs/PROJECT_CONTEXT.md

| Lines | R | E | J |
| --- | --- | --- | --- |
| 3–8 | | | Dated scope, provenance, pre-implementation status, authority of physical evidence over historical references |
| 12–27 | | Participant roles, future desktop-off behavior and link classification, explicit coverage of compared strategies/metrics in experiment data | Low-cost objective, research priorities, usefulness of comparative or negative results, reuse and purchase reasoning, limits of pooling, autonomy and feasibility of transparency |
| 31–42 | | Decision IDs and statuses, participant identifiers, role exclusion and wired data-path declaration | User decisions D-001 through D-008, including administrative authority, required resource categories, latency priority, asset compatibility and example weights |
| 43–59 | | Proposal/hypothesis status and supersession link shape | P-001–P-008, H-001–H-005 and F-001–F-002, tentative hardware/software/topology choices, lack of purchase or architecture approval, retaining decision history |
| 65–79 | | Node keys and capacity/ISA/link field types if used as inventory inputs | Historical catalog attributes, intended operating systems and proposed roles, uncertain on-device values |
| 81–91 | | Derivable totals, role/benchmark attribution | Usable capacity limitations, DDR generation compatibility, condition uncertainty, purchase authority, desktop catalog and external reference status |
| 95–99 | | Required survey field shape, units, provenance, recognized secret/identifier patterns, read-only collector and no privileged dependency | Choice and availability of inspection tools, device and battery safety, access limits, redact unexpected private data |
| 103–123 | | Future API/role and data-route restrictions, job/result survival when desktop disconnects | Reference topology and separation of authority/control and data responsibilities, temporary Acer hop and single point of failure, future availability goals |
| 129–152 | | Future topology IDs, path/hop and readiness schema, private listener behavior | Candidate N0/N1/N2 wiring, USB/tunnel and link limits, safe teardown and authorization, differences between wired LAN and isolation, gateway constraints |
| 156–170 | | Derived cost totals if historical estimates become data | Dated prices, candidate equipment, suitability/charging/temperature, existing parts and unknown conditions, proposed purchase order |
| 176–183 | | Unit conversions and theoretical-bandwidth calculations if used by reports | Assumptions, overhead, bottlenecks and distinction between theoretical and measured values |
| 189–193 | | Future partition identity, concurrency, zero-work assignment, retry/idempotency and status/result contracts | Candidate scheduling choices, workload decomposition and data-locality goals, barrier and straggler trade-offs |
| 197–207 | | Candidate quota, ownership and pressure limits once memory is implemented | Node-local memory and object model, proposed experimental progression, reserving resources, consistency and recovery policy choices |
| 211–229 | | Allocation arithmetic, objective constraints, overflow outcome, transfer and break-even calculations as fixtures once used | Example weights and throughput, uncertain best node, choice of spill/wait/reject, contention and overlap limitations, candidate allocator/scheduler components and incremental scope |
| 233–235 | | Future storage identifiers, quota, copy and restore contracts under an approved policy | Initial namespace and placement proposals, recoverability and backup requirements, locality priorities and deferred mount/RAID/production-data work |
| 239–247 | | Explicit message size, queue, wait, control/auth and input-validation limits once implemented | Latency/cost model assumptions, illustrative trade-offs, transport and tuning candidates, contention and isolation implications |
| 251–272 | | Evidence labels, run provenance, participant/strategy/size matrices, correctness and storage test boundaries where implemented | Which experiments are worthwhile or safe, scope of local evidence, desktop role, choice of workloads and supported sizes or devices |
| 276–285 | | Metric names and units, percentile method and counts, monotonic requester RTT, equivalent payload/digest, repeat/order policy, provenance, speedup formula and representation of unavailable values | Test conditions and comparability, interpretation of one-way and cold/warm readings, meaningful baselines, sufficiency of sample sizes, applicability of speedup and attainable data |
| 289 | | Manifest fields, evidence discriminator, ignored raw-artifact path | Picking a format for a new producer and retaining/releasing evidence appropriately |
| 293–297 | | Compatibility probes against chosen node, runtime and dependency versions | Historical technology candidates, scope and platform caveats, prioritization and adoption choices |
| 303–314 | | Phase/check identifiers, testable correctness, timing, role, integrity, recovery and exposure predicates when features exist | Original roadmap, physical milestones, phase priority, valid negative results, current gaps and when to set thresholds |
| 318–338 | Existing tree, shared verify command, and ignored `results/` | Agreement between file links and repository layout | Separation of engineering and measurement responsibilities in the original proposal |
| 340–344 | Existing deterministic local gate and loopback label | Contract shapes, single status, evidence/commit linkage, and distinct lab/simulation labels | Work sequencing, genuine review/evidence, authorization, run classification and prohibited invasive or autonomous work |
| 348–372 | | Relative links where applicable | Open hardware, runtime, path, stack, workload and policy questions, historical WAN reference and external reading |
| 376 | | Stable IDs and evidence labels can be validated | Retaining the dated original record, separating confidence and authority, and keeping illustrations out of claimed results |

### docs/architecture.md

| Lines | R | E | J |
| --- | --- | --- | --- |
| 3–5 | Shared check and loopback flow, versioned config/results, code modules | Socket/timing ownership can be checked at the module boundary if needed | When to extract an interface and broaden the measurement harness |
| 7 | | Future endpoint/topology/order/repeat fields, dataset digest and units, explicit missing values, equivalent comparison inputs | Conditions for deriving an evidence-based regression gate |
| 13–20 | Ignored raw-results directory | Artifact locators and manifest shape, ADR fields and supersession links, contract/spec links | Record authority, preserving rationale and user decisions, interpreting catalog data and actual observations |
| 24–30 | Verification entry point | Task structure and closure evidence | Choosing scope, reviewing, documenting material blockers and handoff quality |
| 34–44 | | Execution enum, required handoff evidence fields | Environment choice and limits, physical access, authorization, availability of exact inputs and suitability of redacted evidence |
| 48 | Command, socket skip and CI live check, echo and result checks, absence of latency threshold | | Require actual socket evidence where needed |
| 49–51 | | Evidence labels, retained samples, equivalent work, future route/role/clock probes and failure fields | Lab authorization and trustworthiness, meaningful comparability, evidence review, justified thresholds and negative results |
| 57–62 | Source attribution and limits of the loopback mechanism | Logical evidence label and recorded source state | Gaps in device capabilities, wired topology, coordinator resilience, and choice of credible comparisons |

### docs/codex-cloud.md

| Lines | R | E | J |
| --- | --- | --- | --- |
| 3 | | Checkout commit and clean state | Standing environment name, privacy, connection and branch choice, published revision prerequisite |
| 7–15 | Required tools, RTK pin/hash/install path, IPv4-only benchmark and install entry point | | Provider-side setup, allowed network services, permissions and suitable hardware |
| 19–31 | Install/check commands exist | Exact revision and clean checkout probe | Historical managed SHA-256 failure, known working branch and commit, environment publishing blocker and reusable fallback command sequence |
| 36–38 | Scoped `GH_TOKEN` use and read/edit permission checks in preflight | | Observed default identity's project blocker, owner-managed credentials and approvals, scopes and service setup, unverified hosted secret |
| 42–48 | Preflight command, read-only checks, local versus cloud branches and live socket enforcement | Recorded evidence may be emitted by the preflight | Run from a fresh published environment, distinguish reported permission from proven writes |

### docs/decisions/0001-local-harness.md

| Lines | R | E | J |
| --- | --- | --- | --- |
| 3–11 | Shell gate, bounded standard-library Python loopback with versioned JSON, default raw artifact exclusion | Contract/spec/result references and record structure | Foundation scope, physical access uncertainty and choice of repository-local records |
| 15–17 | Initial loopback mechanics and standard-library capabilities | | Rejected alternatives, trade-offs and prerequisites for revisiting them |
| 21–23 | Runtime dependency and schema identity | Consumer version checking, relative links | Retention needs, evidence limits, future transport and device choices |

### docs/decisions/0002-technology-evaluation.md

| Lines | R | E | J |
| --- | --- | --- | --- |
| 3–11 | | Pin a chosen build | Accepted research direction, relevance of workloads and constrained devices, preference for current versions and justified previews |
| 12–14 | | Equivalent inputs/output verification, normalized fields, environment provenance, physical evidence labels and role/link metadata | Appropriateness of baselines, workload metrics, evidence of permission/reachability, and interpreting results or unavailable readings |
| 18–20 | | Relative links and ADR evidence fields | Rationale for testing current candidates against baselines, decision to adopt a technology |

### docs/experiments/EXP-001.md

| Lines | R | E | J |
| --- | --- | --- | --- |
| 3–7 | Persistent/reconnect strategies and their order | Relative links | Hypothesis and admissibility of equal, higher or lower median |
| 11–17 | CLI procedure, output rejection, loopback bind/port, seeded payload, verified echo, concurrency, warmups, monotonic timing and connect boundary | | Human command example |
| 21–23 | Publication mechanism, output fields, SHAKE-256 workload, config limits, units, nearest-rank summary, jitter and total time | | Preserve the evidence and exact config, destination support when choosing a filesystem |
| 27–29 | Exit codes, failed partial reports, verification state, counts, incomplete summaries and absence of timing target | | Within-run interpretation, percentiles under small samples, elapsed-time sensitivity and hardware limitations |

### docs/experiments/EXP-002.md

| Lines | R | E | J |
| --- | --- | --- | --- |
| 3–7 | EXP-001 comparison mechanics already exist locally | Task, inventory and future config links | Preconditions, hypothesis and valid outcomes |
| 11–12 | | Future participant/topology enums, endpoint restriction, role exclusions, reachability/teardown and missing-direction shape | Which physical routes work, proof and permission for each, and interpreting a USB tunnel |
| 13–14 | Loopback already verifies the entire seeded echo and times RTT on the requester | Planned config (64-byte, serial, 100 warm-ups, 2,000 samples, five pairs, alternating order, seed, deadline and jitter), future lab timing and explicit missing readings | Selection and safe adjustment of initial experiment conditions |
| 18–20 | | Comparable-run fields, counts, metrics/digest/errors, incomplete report retention, evidence label, distribution calculations, no absolute threshold | Actual comparability, interpretation of spread or order effects, authorized partial coverage and deferred workloads |

### docs/github-workflow.md

| Lines | R | E | J |
| --- | --- | --- | --- |
| 3, 9–14 | CI runs in Actions and raw artifacts are ignored locally | Board status enum and required issue/closure/PR links if integrated | Remote source ownership and methodology, actual review and why work is blocked |
| 18 | | One-to-one migration of stable task IDs, links and milestone mapping after authorized access | Historical draft cards and source-of-truth cutover after independently verified migration |

### docs/hardware/inventory.md

| Lines | R | E | J |
| --- | --- | --- | --- |
| 3, 7–18 | | Logical node IDs, field schema/units, explicit unavailable and pending states | Real field observations are pending, condition and compatibility of each device |
| 22, 26–31 | | Structured path, equipment and route fields | N0 selection and facts about LAN, cables, placement, charging, tethering, tunnel, routing and NAT |
| 35–38, 42 | | Provenance shape, required units/conditions, explicit reason for unavailable, known identifier patterns, reachability test | Safe read-only survey, corroboration of actual wired routes, missing observations and unstructured privacy review |

### docs/milestones.md

| Lines | R | E | J |
| --- | --- | --- | --- |
| 3, 7–12 | | Link/milestone/contract mappings can be validated when integrated | Remote ownership, closure with evidence, and accepted result types |
| 14 | | Release shape and version match, future CPU/RAM/storage participation, desktop independence and verified result probes | Authorization and evidence to accept the integrated experiment and its comparison, policy for the first major release |

### docs/verification.md

| Lines | R | E | J |
| --- | --- | --- | --- |
| 7–13 | Current check commands and Python matrix are in executable sources | Link and syntax checks, diff checks, CLI artifact contract | Observed outcomes, sandbox restriction, fixed inputs and identity of the verified context blob |
| 17–26 | | Artifact hash, counts, label, status and source-state data if the historical raw artifact is available | Historical run, retained artifact, measured percentiles, dirty-checkout and one-host limits, unconfirmed lab access |
| 30–45 | | Record shape and artifact validation where available | Observed hosted/local checks, exact revisions, UUID/timestamp/digest, workload, provenance and limits |
| 51–56 | | | Historical change inventory tied to the foundation task |

### docs/versioning.md

| Lines | R | E | J |
| --- | --- | --- | --- |
| 5, 8–10 | | Commit shape, nonempty scope and description | Semantic type/scope and whether the description explains the change concisely |
| 15, 19–23 | Result schema version and run attribution | Tag shape, runner version agreement, lower digit reset once bump and predecessor are known | Choosing the release/feature/fix increment and tracking schema compatibility |

### tasks/ENG-000.md

| Lines | R | E | J |
| --- | --- | --- | --- |
| 5–8, 12–20 | Existing CLI, loopback and no externally reachable listener | Task fields, links, local verification entry point | Closed scope, lightweight tools and preserving accepted user decisions |
| 24–32 | Verification, baseline structure, payload validation and CLI entry point | Navigation, contract/closure link structure and representative output verification | Evidence interpretation, historical acceptance and structure review |
| 36–40 | | | Actual closure evidence and successor prerequisite |

### tasks/ENG-001.md

| Lines | R | E | J |
| --- | --- | --- | --- |
| 5–8, 12–20 | | Task fields, redaction patterns and explicit unavailable reason | Blocked status and objective, physical approval, existing equipment and tool permissions, candidate N0 and laptop path |
| 24–31 | | Dated observations, field set, units, context, tools, explicit blocked paths and evidence references | Accuracy of observed capacity and rates, feasibility and next-pair choice |
| 35–39 | | | Reviewed survey/expected evidence and unconfirmed device access |

### tasks/ENG-002.md

| Lines | R | E | J |
| --- | --- | --- | --- |
| 5–8, 12–20 | EXP-001 local comparison already exists | Task fields, participant identities, wired topology and authorized listener scope as runtime gates | Objective, first pair, authorized lab access, expanded coverage belongs to ENG-003 |
| 24–32 | Local harness emits monotonic verified RTTs, summaries and provenance for EXP-001 | Planned run parameters, route/process evidence fields, repeated trials/order, integrity, metrics, run labels and failure reports | Real physical placement, comparability and interpretation, Cloud/Local handoff decision |
| 36–40 | | Link types for experiment, config and evidence | Planned deliverables and unmet physical prerequisite |

### tasks/ENG-003.md

| Lines | R | E | J |
| --- | --- | --- | --- |
| 5–8, 12–22 | | Task fields, six ordered pair coverage, configured workload/conditions, storage target restrictions where implemented | Scope, phone path milestone, authorized device limits, choice of comparable topology and coverage |
| 26–33 | | Attempted/measured/blocked states, typed per-node/pair metrics, correctness, explicit missing measurements and provenance | Comparing eligible results, checking physical conditions, evaluating limitations |
| 37–41 | | Evidence record shape | Expected records and first wired baseline dependency |

### tasks/ENG-004.md

| Lines | R | E | J |
| --- | --- | --- | --- |
| 5–8, 12–22 | | Task fields, deterministic workload/inputs/checksums and phase timings, participant counts | Performance question, bounded workload selection, milestone closure, coverage, and scope exclusions |
| 26–33 | | Missing/failed partitions, reference equality, equivalent work, phase durations, result retention and desktop-off probes | Which observations support a conclusion, approved wired access and value of distribution |
| 37–41 | | Evidence and checksum record shape | Expected comparison and pending workload/baseline |

### tasks/README.md

| Lines | R | E | J |
| --- | --- | --- | --- |
| 3, 7–11 | | Backlog entry links, complete and unique task coverage, prerequisites before closure | Priority of authorized tasks, local status authority until verified migration, grouping by outcomes |
| 13 | | ID syntax/uniqueness, enums, linked acceptance/closure evidence and blocked reason | What is actionable, legitimate progress or adequate evidence |

### tasks/TEMPLATE.md

| Lines | R | E | J |
| --- | --- | --- | --- |
| 1, 5–8 | | ID and field shape, execution enum, dependencies | Phase and environment choice, external prerequisites |
| 12, 16, 20, 24, 28, 32, 36 | | Required sections, structured evidence links | Meaningful goal, task boundaries and risks, adequacy of acceptance checks, the verified state and next action |
