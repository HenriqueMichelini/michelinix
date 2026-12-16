# ENG-004 · Partitioned compute comparison

Measure whether two or three wired nodes finish the same verified workload sooner than the fastest eligible single node. Launch one process per assigned node and give each one contiguous range. The participant order fixes assignment. Unequal primality-test costs and differing node capacities can leave the last worker on the critical path. [Task contract](../../tasks/ENG-004.md) · [Compute and measurement rules](../PROJECT_CONTEXT.md#61-compute)

## Workload and eligibility

Use the EXP-003 CPU trial unchanged for the whole comparison cohort. The generated input is the interval `[2, 200000)`. Every scenario executes the same trial-division work once per candidate and must return 17,984 primes summing to 1,709,600,813. The fixed plan calls for two warmups and five measured repetitions per scenario. The coordinator derives consecutive IDs and deterministic bounds with the ENG-007 planner. The worker hashes each record over its ID, bounds and result. The coordinator verifies every record and the aggregate against the plan. The aggregate SHA-256 covers compact, sorted-key UTF-8 JSON of `prime_count` and `prime_sum`. [Registered CPU trial](../../config/cpu-prime-plan.json) · [EXP-003 workload and checksum](EXP-003.md#workload-and-verification)

Start with each eligible node's ENG-003 `cpu-run --node NODE` report and conditions record. Keep the original run IDs, plan, correctness, commits, and runtime, thermal, power and load observations. A candidate needs a complete verified baseline with the registered workload. Its sequential samples measure reduction alone. For speedup, re-measure each eligible single node with the `run` command and no peers, which uses one full-range partition and the same end-to-end boundaries as the multi-node scenarios. Verify that each measured result has the same checksum as the sequential reference. Use the lowest median end-to-end duration among the matched, complete single-node cohorts. [ENG-003 CPU baseline handoff](eng-003-baselines.md#cpu-reference-for-eng-004)

## Timing and coverage

`scripts.cpu_comparison run` creates a fresh directory for a single warmup or measured attempt. Submit attempts serially across scenarios. Within an attempt, dispatch each phase concurrently to all workers and wait at each phase boundary. All intervals use a single coordinator monotonic clock. The per-worker `execution_ns` uses that worker's monotonic clock from range evaluation through calculation of its record digest. Use those durations to inspect imbalance. Coordinator execution also includes process launch, worker provenance capture, local result publication and wait for the last worker.

| Interval | Included work |
| --- | --- |
| Preparation | Node-side run setup, context and plan checks, revision capture, partition assignment and run directory creation. |
| Outbound transfer | Serialize and send assignments, open and wait for worker commands, and stage each request on its worker. |
| Execution | Run one process per worker concurrently, evaluate and hash each partition, and publish and retain its record on that worker. |
| Inbound transfer | Start result reads, return each completed worker record to the coordinator, and wait for all reads. |
| Aggregation | Decode and retain received worker records, check the assignment and reference, and publish the verified `result.json`. |
| Teardown | Finish collecting the coordinator's child-task executor. |
| End-to-end | Sum of the six intervals. Written to `manifest.json` after timing, along with run labels, plan, source, runtime, phase coverage, result, digest and errors. |

Transfer includes SSH setup and command startup on a wired peer. Local children exchange the small request and response over pipes and stage on the same host's storage. The generated workload has no materialized input to copy. Report transfer as elapsed time for each phase, which includes staging and invocation costs. Do not infer an on-wire byte rate from these samples. Provisioning, external submission, warmup attempts, final manifest writing and later operator retrieval fall outside the measured attempt. Waiting or overlap between workers stays inside its measured phase. Sum the coordinator's intervals for decomposition. Keep samples from each worker separate from coordinator phase totals.

`run` returns 0 for a verified result, 1 for a recorded failed attempt and 2 for command, configuration or publication errors. Each worker stage has a 60-second deadline. The runner does not retry. Keep failed attempts and partial worker artifacts, and label any manual rerun as a new run. A run that failed before manifest publication needs an operator record with the command, exit status, failure and remaining artifacts. Never reuse a run directory. Publish accepted results only after all planned partitions have passed integrity and reference checks.

## Local rehearsal procedure

Run these entry points from the checkout with Python 3.11 or later. Repeat the end-to-end command for one, two and three local workers, with the registered warmup and measured counts. Start with `1, 2, 3` workers for odd repetitions and `3, 2, 1` for even repetitions within each set. The `local-validation` manifests identify local workers by `local-1` through `local-3`.

```sh
python3 -B -m benchmark_harness cpu-run \
  --plan config/cpu-prime-plan.json --output results/eng-004-local/reference.json

python3 -B -m scripts.cpu_comparison run --plan config/cpu-prime-plan.json \
  --trial measured --repetition 1 --local-workers 3 \
  --output results/eng-004-local/measured-1-workers-3
```

Replay the worker manifests' `record` objects as a JSON array via `cpu-partition --results`. Omit a record and run the same replay with a new output to preserve a missing-partition failure. Compare the verified end-to-end digest to the `cpu-run` reference. [ENG-007 replay and failure checks](EXP-003.md#verify-a-local-partition-plan)

## Local rehearsal results

On 2026-12-16, the Windows AMD64 development host ran Python 3.15.2 from a dirty checkout based on `22d7ac6eb178b40ef5223bc73713d28a3e1bb9950fb218c46d0da070f15c9ad5`. The sequential reference passed both warmups and all five measured repetitions. Each of the 21 end-to-end attempts passed preparation, outbound staging, worker execution, record collection and aggregation. The result was 17,984 primes summing to 1,709,600,813 in all cases. The verified result SHA-256 was `2f635bc976d0f7cc01b006758a19a2f2c942e8ec94d51f7d0cc4d01d2a841965`.

| Local workers | Measured attempts | Preparation median (ms) | Outbound stage median (ms) | Execution median (ms) | Inbound stage median (ms) | Aggregation median (ms) | End-to-end median and range (ms) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 5 | 215 | 418 | 483 | 182 | 5 | 1,278 (1,260–1,393) |
| 2 | 5 | 226 | 491 | 527 | 226 | 6 | 1,457 (1,407–1,583) |
| 3 | 5 | 206 | 593 | 616 | 296 | 8 | 1,834 (1,588–2,006) |

Phase statistics use each phase's own median. Teardown was below 1 ms at the median for every configuration. More local workers increased median end-to-end time in this rehearsal, which includes process startup and staging on one host. Reversed result order passed replay. Omitting partition 1 and corrupting partition 3 each produced a failed replay and exit 1. The end-to-end attempt with an altered reference sum reported `ReferenceMismatch`, returned exit 1 and left no verified `result.json`.

Raw evidence is retained in `results/eng-004-local-20261216-v1/`. `summary.json` records the commands, sample and run IDs, coverage and durations. The SHA-256 of `SHA256SUMS`, which covers 185 files including the exact runner source, is `fbf5107d88577e467ec2674b503adb5daf1690871ea0d10554502b95d848ebaa`. The standalone sequential reference run ID is `575a494b-dade-4910-9e4a-574b18501861`.

No eligible measured physical baseline was available for this rehearsal. Inter-node transfer, cluster speedup and desktop independence still need physical evidence.

## Physical run plan

1. Obtain approval for the physical operations, device access and any service exposure. Before a peer attempt, corroborate actual wired reachability for the coordinator's direction to each worker, including the selected source interface and address, return route, and phone Wi-Fi and mobile data state. Use an existing, approved SSH endpoint with provisioned node-to-node authentication, an out-of-band verified host key pinned in the private `--known-hosts` file, and the proven numeric wired peer and source addresses. The runner binds the supplied source address and does not load SSH client configuration. An unproven route, an unavailable authenticated endpoint or missing runtime stays blocked. [Field inventory](../hardware/inventory.md#wired-path-readiness) · [ENG-003 path coverage](eng-003-baselines.md)
2. Put the same clean checkout and registered plan on all participants. Use an already-approved process supervisor or `nohup` on a participating coordinator. Keep its control session, worker processes and result storage on the nodes. Prepare a private `--context` JSON on the coordinator with three nonempty strings named `topology`, `path_evidence` and `conditions`. Reference the approved path observations and matched ENG-003 conditions. Record power, screen state where applicable, load, initial thermal state, runtime and observed constraints before each attempt and any material change afterward. No role depends on the desktop or an SSH jump through it.
3. Register one scenario for each eligible single node, each supported pair, and all three nodes if there is a confirmed coordinator path to both peers. The scenarios are Acer, Toshiba, Galaxy M31, Acer–Toshiba, Acer–Galaxy M31, Toshiba–Galaxy M31, and Acer–Toshiba–Galaxy M31. Mark each as planned, measured, partial or blocked with a reason. Record the actual coordinator and peer assignment order per scenario. Use one agreed order in odd repetitions and its reverse in even repetitions across scenarios, with the same registered warmups and five measured attempts. Execute each configuration through its participating coordinator and retain stdout, stderr, manifests and worker files. A single-node physical attempt has `real-hardware` evidence and `local-files-and-pipes` transport.
4. Submit one additional physical verification attempt after a verified pilot. Place its launcher and output on the coordinator with stdin detached and keep the coordinator and workers awake under their approved settings. Confirm the coordinator's accepted submission marker before disconnecting the desktop with authorization. Allow a short, registered grace interval for disconnection. At the coordinator, record the observed disconnection time, confirm that the timed workload starts and completes while the desktop is offline, and verify the retained result before restoring desktop connectivity. Keep safety and routing separate from desktop power or network state.
5. Afterward, compare verified checksums and phase coverage against the selected single-node reference. Report individual end-to-end samples, median and range, phase breakdown, the slowest worker, and coverage per scenario. Compute `median(best eligible single-node) / median(scenario)` for each matched, complete scenario. Report where distribution helped or hurt and note observed transfer, worker imbalance, thermal or runtime limits. Keep unmatched, failed and partial evidence with its reason. Retain a verified three-node run and the milestone's other evidence before claiming milestone closure. [Milestone 4](https://github.com/HenriqueMichelini/michelinix/milestone/4)

Use one `--peer` tuple per additional participant. The values below are shell variables for already verified, operator-supplied settings. Running without `--peer` keeps all phases on the coordinator. Keep connection details in private experiment files.

```sh
python3 -B -m scripts.cpu_comparison run --plan config/cpu-prime-plan.json \
  --trial measured --repetition 1 --coordinator "$COORDINATOR" \
  --context "$CONTEXT" --known-hosts "$PINNED_HOST_KEYS" \
  --peer "$PEER_NODE" "$PEER_USER_AT_WIRED_IP" "$COORDINATOR_WIRED_IP" "$PEER_PORT" "$PEER_CHECKOUT" \
  --output "$FRESH_RESULT_DIR"
```

Launch a separate desktop-independence check from a participant checkout. In this example, the node-owned script `results/eng-004-submit/run.sh` runs the reviewed comparison command. Create the submission directory and script beforehand with a fresh result path. Read `events.log` on the coordinator to verify receipt before disconnecting. Record the offline observation using the coordinator's clock or console.

```sh
nohup sh -c '
  date -u "+submitted %Y-%m-%dT%H:%M:%SZ"
  sleep 20
  date -u "+starting %Y-%m-%dT%H:%M:%SZ"
  sh results/eng-004-submit/run.sh
  run_status=$?
  date -u "+finished %Y-%m-%dT%H:%M:%SZ"
  printf "exit %s\n" "$run_status"
  exit "$run_status"
' </dev/null >>results/eng-004-submit/events.log 2>&1 &
```

Keep coordinator manifests, final results, node-side assignments and worker artifacts, source and configuration identifiers, conditions and coverage records, and the offline submission and retrieval observations. Wired peers retain `results/eng-004-workers/<run_id>/<node>/` in their own checkout. Preserve raw artifacts in node workspaces and copy them to approved retention after the check. Record SHA-256 for the copies and redact routes, addresses, credentials and hostnames before sharing.
