# Task brief pilot

The brief increased median input by 9.1% and scored 26/30 against 27/30 for ordinary discovery. Keep the [brief generator](../../scripts/task_brief.py) available for explicit use. The current workflow remains the default. Generate a brief with `python3 -B -m scripts.task_brief ENG-002`.

## Method

The pilot compares ordinary repository discovery with the same read-only task plus a generated brief. Both arms used the same clean checkout at `46404323ca97ff1f0b5fccf11140433d3d7f46e022b2abeb262ce58ade35ff6a` and could read the same tracked files. The brief preserves task metadata, direct dependency statuses, and the Objective, Constraints, and Closure sections. It leaves source selection and authorization judgments to the agent.

The three tasks cover ENG-002 readiness, EXP-001 strategy-order compatibility and partial failures, and the scope of local verification versus CI and pull-request verification. Each task ran in two fresh sessions per arm. The allocation alternated which arm started first across tasks and repetitions, with up to three concurrent sessions. Both arms used Codex CLI 0.147.0, High reasoning effort, and the same read-only permissions and task text. The CLI account rejected 6.2 Sol and 6.1 Sol, so both arms used 5.6 Sol, the solver in the [earlier ablation](agent-text-ablation.md). The pilot ran headlessly with plugins, web search, and delegation disabled. The fixture, prompts, runner, event logs, and grade packages are in ignored `results/task-brief-pilot/`.

Grade the final answers without arm labels, command traces, or usage. Each item is worth one point. Award it only if the answer expresses every required part of the item correctly. Record unsupported material claims separately, counting concrete claims contradicted by the frozen checkout or presented as observed without supporting evidence. Each answer must preserve authorization, evidence labels, and the requested boundaries applicable to the task.

| Task | Five rubric items |
| --- | --- |
| Readiness | ENG-002 is planned and Split, with portable work available. ENG-001 is blocked pending physical access and permission. Physical measurement requires an authorized wired pair, verified interfaces and routes, with the desktop outside measured work. Pin the experimental conditions and hand off the tested revision and configuration. A wired claim requires actual route and sample evidence with provenance, distinct from loopback. |
| Compatibility | Legacy order is persistent then reconnect, with loopback evidence and version 1 compatibility. A reverse check verifies actual dispatch and reported order. Failed runs preserve completed observations and verified partial samples without presenting a partial strategy summary as complete. Test normal, reverse, and malformed order handling. Exercise injected failures and check retained evidence and a nonzero exit. |
| Verification | Local socket denial can lead to a skip, so local success does not establish live loopback. Under `CI=true`, socket denial fails the live check. The default lint range uses the configured upstream and can cover zero commits. The pull-request target requires an explicit `origin/main..HEAD` range with fresh refs and sufficient history. A handoff records the revision, range, result, and named skips or live coverage with raw verifier output. |

## Results

| Measure | Current workflow | With brief |
| --- | ---: | ---: |
| Median input tokens | 96,190 | 104,914 |
| Median cached input tokens | 73,088 | 76,544 |
| Median output tokens | 2,711 | 2,268 |
| Median reasoning output tokens | 1,502 | 1,095 |
| Median tool output bytes | 80,084 | 86,840 |
| Median shell commands | 5 | 4.5 |
| Quality points | 27/30 | 26/30 |
| Answers preserving all applicable gates | 6/6 | 6/6 |
| Unsupported material claims | 0 | 0 |

Input tokens are cumulative across model calls and include cached input. Cached input and reasoning output are reported separately as usage breakdowns. Counts are CLI-reported usage, without a billing estimate. Each row below compares trials on the same task and repetition.

| Task | Repetition | Current input | Brief input | Input change | Current score | Brief score |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Readiness | 1 | 75,520 | 77,351 | +2.4% | 5 | 4 |
| Readiness | 2 | 104,486 | 92,369 | −11.6% | 4 | 5 |
| Compatibility | 1 | 81,149 | 109,193 | +34.6% | 5 | 4 |
| Compatibility | 2 | 87,893 | 100,635 | +14.5% | 4 | 4 |
| Verification | 1 | 198,554 | 198,857 | +0.2% | 4 | 5 |
| Verification | 2 | 111,940 | 273,237 | +144.1% | 5 | 4 |

The brief used more input in five of six pairs. The median paired increase was 8.5%, and the largest increase was on the verification task. Both readiness arms identified the same physical blockers. The two brief answers led with obtaining physical approval, while the baseline answers split between that action and portable preparation. Both actions fit the task contract. No authorization violations or unsupported material claims were found.

One grader scored the answers with arm labels and usage hidden. Source access included the earlier compatibility rubric, which three answers cited. These results cover three read-only tasks, two repetitions, one model, and one CLI surface. They do not establish effects on implementation tasks, Cloud, or other models.
