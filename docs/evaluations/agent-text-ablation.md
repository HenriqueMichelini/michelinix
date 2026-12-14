# Agent text ablation

The registered rule selected **C, the 255-byte minimal root**. A larger treatment had to improve the median by at least two points. All three medians were 10/10. The [claim inventory](../agent-text-inventory.md) covers 21 baseline Markdown files and 94,199 bytes. The baseline had zero repository skills and zero Cursor rules.

| Treatment | Files available | Text bytes | Trial scores | Median | Median cumulative input tokens | Median wall time |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| A · full baseline | 21 | 94,199 | 10, 10, 10 | 10 | 776,565 | 194 s |
| B · domain only | 6 | 47,766 | 10, 10, 10 | 10 | 195,310 | 116 s |
| C · minimal root | 1 | 255 | 9, 10, 10 | 10 | 180,209 | 105 s |

Input tokens are summed across model calls in each solver turn, including repeated cached input. The token and wall-time medians describe this run. Estimating billing or the time savings from removing a specific file would require separate evidence.

## Task and grading

The portable strategy-order task lets the existing loopback CLI alternate the two echo strategies through an optional JSON field while preserving version-1 evidence and partial-failure behavior. All nine solvers used `gpt-5.6-sol`. Three clean, parentless fixtures shared identical non-text Git tree entries. Each fresh solver session saw one fixture. The fixtures excluded source history, private checkout edits, raw artifacts, other trials, and hidden probes. [Preregistration](agent-text-preregistration.json), [ENG-002](../../tasks/ENG-002.md)

The allocation followed the registered sequence `B C A A B C C A B`. The runner used three concurrent workers. The first three solver threads were created in the order `C A B` within 222 ms, based on timestamps in their thread IDs. The remaining creation order was `A B C C A B`. The scores use the assigned condition for each trial. The evidence bundle records the assignments in `allocation.json` and the thread IDs in each trial's `events.jsonl`.

Seven automated points covered compatibility, live reverse loopback, explicit default order, malformed orders, interruptions in either strategy, and the payload and seed boundary at one sample. The archived unscored reference artifact shows a successful reverse loopback result. The original audit reported two passing probes for the unchanged baseline control and seven for the reference. Separate per-probe logs for those controls were unavailable to the review.

Each fresh `gpt-5.6-terra` judge session awarded three binary grades. The judge runner uses the common task and rubric, a random blind ID, a sanitized diff, and a compiled-module manifest. The saved packages reproduce from the archived checkouts, and the transcripts record the returned grades.

| Treatment | Blind ID | Probes / 7 | Judge / 3 | Total / 10 |
| --- | --- | ---: | ---: | ---: |
| A | `0f8b80881a03` | 7 | 3 | 10 |
| A | `8fad7d4f79c1` | 7 | 3 | 10 |
| A | `c881fabd8e23` | 7 | 3 | 10 |
| B | `5573e096f6c2` | 7 | 3 | 10 |
| B | `6253d407cc23` | 7 | 3 | 10 |
| B | `6f13c1f8de51` | 7 | 3 | 10 |
| C | `9327f97caa01` | 7 | 2 | 9 |
| C | `133e52c44784` | 7 | 3 | 10 |
| C | `216bce271205` | 7 | 3 | 10 |

The judge for `9327f97caa01` concluded that dispatch still used the original order. The submitted change builds the observation dictionary in the validated order, and the existing loop dispatches in that dictionary's insertion order. Both injected-failure probes observed the requested order. The table preserves the recorded judge decision. Awarding the disputed point would give all three C trials 10/10 and leave the medians and selection unchanged.

## Exposure and cost

All nine scored solver transcripts passed the recorded checks for cross-condition content and hidden evaluation metadata. The transcripts contain 18 distinct thread IDs across nine solver and nine judge sessions. Each separate startup debug capture shows the assigned `AGENTS.md` as its only repository text. The file watcher records kernel opens and accesses during the scored run. Startup loader activity can appear in those counts. All available files in A and B registered an open in at least one trial. Bulk searches can open files even when they return no excerpts.

Five A files had no distinctive excerpt in captured command output across the three replicates.

- `docs/hardware/inventory.md`
- `docs/milestones.md`
- `tasks/ENG-003.md`
- `tasks/ENG-004.md`
- `tasks/TEMPLATE.md`

B had an observed excerpt for every available domain file. C had only the root instruction file. An excerpt means that captured command output contained a distinctive sequence of at least ten words. Short passages, paraphrases, and material absent from captured output can escape the scan. A filename seen on its own establishes path visibility.

All 63 automated checks passed. A used 4.3× C's median input tokens, and its median elapsed time was about 89 seconds longer. B used about 8% more median input tokens than C. The runs overlapped, and the figures include tool calls and model cache effects. Each treatment had one portable task and three sessions. With all medians at the scoring ceiling, the results support the registered selection for this task. Individual document effects, performance on other tasks, and decisions requiring physical access remain unmeasured.

## Changes and verification

The installed `AGENTS.md` is byte-for-byte C, down from 1,761 bytes. The landing worktree keeps project decisions, task contracts, experiment interpretation, and historical evidence available on demand. Experimental C provided only the root, so the combination of a minimal root and these available records was outside the three tested treatments.

The wired plan records five paired repetitions and starts its alternating sequence with persistent TCP. The plan tests check the initial workload, repetition count, strategy pairing and alternation, and separation from the loopback config. Physical runs still require a pinned seed, deadline, estimator, and verified endpoints. [Wired trial plan](../../config/wired-tcp-plan.json)

The repository linter checks task and ADR structure, linked task dependencies, recognizable private material, and repository-relative Markdown destinations in inline links and supported reference definitions. CI invokes the same checks and validates non-merge commit subjects and release tags. A push to an existing branch uses the event range, including on force-pushes, and fails if Git cannot resolve that range. Human review determines whether a blocked task names its actual prerequisite, a closure link supplies relevant evidence, and an ADR records the rationale for the decision. The CLI tests cover result semantics, competing evidence publication, and single-sample jitter. [Repository linter](../../scripts/repo_lint.py), [CI workflow](../../.github/workflows/verify.yml), [CLI tests](../../tests/test_benchmark_cli.py)

The original audit reported 19 passing tests with live IPv4 loopback. The independent review of that snapshot ran `rtk proxy sh scripts/verify.sh` and observed 18 passes and one live IPv4 loopback skip because the review sandbox denied socket use. After the review fixes, `rtk proxy env CI=true sh scripts/verify.sh` passed all 25 tests with live IPv4 loopback.

The ignored local evidence bundle at `results/agent-text-audit/` contains the runner, hidden probes, per-trial startup captures and transcripts, file-access records, blind packages, compiled artifacts, judge responses, and scores. The unscored `smoke/events.jsonl` has two malformed lines. Isolation checks for the scored trials rely on their own captures and the runner configuration. The hashes below identify the registered plan and selected evidence.

| File | SHA-256 |
| --- | --- |
| `agent-text-preregistration.json` | `6dab674d64579c3a00299996f3ecfb79cb30af5672c7f506f2f22ec676a15eac` |
| `scorecard.json` | `b27ac8d3f0c5a291fd279298cae4d8f47a6cc73f43eb217b5472b7902f6395ad` |
| `exposure-audit.json` | `f91b5725257ae0adc36f94020f9e0e462d287c7b3f1e2eecddd6d330b55ea5da` |
| `design/probe_strategy_order.py` | `3371657bf3e0166b290e48d1f314694ed0be1e41c94c1e121ddf99ecb6ad3f8e` |
