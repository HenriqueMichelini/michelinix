# ENG-003 · Node and wired baselines

Use the [registered plan](../../config/eng-003-baseline-plan.json) after reviewing the [field inventory](../hardware/inventory.md) and the [first wired RTT procedure](EXP-002.md#prepare-a-wired-trial). The [coverage report](eng-003-coverage.md) records what the lab can currently support. The node and pair records use the logical IDs in the [task contract](../../tasks/ENG-003.md).

## Node capture

Use Python 3.11 or later on the node under test. Record UTC start and finish, exact commit and worktree state, runner and OS/kernel versions, architecture and runtime, power source and battery charge, screen state, cooling setup, background load, and the filesystem for the disposable-file test. Keep the CPU and resource reports separate from observations collected alongside them.

| Phase | Observations |
| --- | --- |
| Idle before the trial | Allow at least 60 seconds of idle observation. Record CPU use, frequency where accessible, OS-visible RAM and available RAM, swap, storage total and free, and temperature per named sensor. |
| Workload | Snapshot the same sources immediately before and after each command. While a trial is active, use the same lightweight sampler at approximately one-second intervals if feasible. Record actual UTC sample times, interval, sensor and units. Short trials may have only before/after observations. |
| Recovery | Record the same counters after 60 seconds of idle. Match agreed starting temperature, power, and background load before the next independent session. Record deviations and why. |

On Linux and Android, use accessible `/proc/stat`, `/proc/meminfo`, `df`, `/proc/diskstats`, and read-only frequency and thermal sources such as `scaling_cur_freq` and named `thermal_zone*/{type,temp}`. On Android, an already authorized battery reading can provide battery temperature and charge. Record the tool version or source, time, sensor, verified units, and sample cadence for each observation. Compute utilization or I/O rates from counter differences over the measured interval. Mark unreadable, unsupported or unsampled values `unavailable` with a reason. Battery temperature describes the battery sensor and CPU temperature requires a CPU sensor. Avoid changing the power governor, thermal policy, caches, or background services to produce a reading.

### CPU reference for ENG-004

Run the [ENG-006 CPU trial](EXP-003.md#run-the-sequential-trial) with the exact registered plan and a new report name. Set `NODE` to the measured node's logical ID and `SESSION` to a unique session label.

```sh
python3 -B -m benchmark_harness cpu-run --plan config/cpu-prime-plan.json \
  --node "$NODE" --output "results/$SESSION/$NODE-cpu.json"
```

The workload performs one sequential reduction over `[2, 200000)`, with two verified warmups and five measured reductions. The reference is 17,984 primes summing to 1,709,600,813. Retain the raw EXP-003 manifest, elapsed samples in nanoseconds, verification digest, actual run ID, and a node manifest linking the observed conditions and resource constraints. Report the per-run median and min–max verified duration, with all raw durations available. For a matched CPU result, verify the node ID, `real-hardware` label, sequential mode, exact plan and result, five durations and two verified warmups, matching source/runtime provenance and recorded conditions. Keep incomplete and failed trials with their reasons. A passing eligible run can identify a candidate for the [distributed compute comparison](../../tasks/ENG-004.md). Its CPU-only timing covers the reduction interval. The distributed comparison requires a matched single-node run at its declared end-to-end timing boundaries.

For an explicitly authorized M31 CPU-only trial, run the CPU command in Termux with `NODE=galaxy-m31` and a new `SESSION`, for example `SESSION=eng-003-m31-cpu-01`. Record the phone's power, screen state, accessible temperature and starting load. Keep this trial phone-local and collect the CPU report and observations before considering further workloads.

### RAM and storage workloads

```sh
python3 -B -m scripts.eng003_resources --profile field --node "$NODE" \
  --output "results/$SESSION/$NODE-resources.json"
```

The field profile runs one warmup and five measurements for each workload. A deterministic seed-42 SHAKE-256 block is prepared before timing and repeated across a 16 MiB RAM buffer or a 32 MiB disposable file. Each repetition uses a new buffer or file. The RAM timings cover allocation and fill, then reading with SHA-256. The storage timings cover write, flush and `fsync`, then immediate reread with SHA-256. Both workloads compare the digest after timing. Report per-stage elapsed time and logical MiB/s (`MiB × 10^9 / elapsed_ns`) with medians and min–max of the verified measurements. The workload includes Python and hashing costs, and the immediate file reread captures cache-assisted behavior. Record OS-visible capacity separately. Each physical RAM and storage workload checks for at least the workload size plus 256 MiB available before running. Each storage trial uses one new file under its workspace result directory and closes and removes it before the next trial. The field profile writes up to 192 MiB of disposable data per invocation. An interruption that prevents cleanup may leave an `eng-003-disposable-*` file in the session directory. Use only a private writable workspace on the intended filesystem.

The command exits `0` when both workloads pass, `1` when it publishes a report with a failed or blocked workload, and `2` on invalid input or a publication error. Use a new output filename for each run.

## Ordered wired trials

An ordered direction means requester → responder. Preserve both [EXP-002 idle pair plans](EXP-002.md#configuration-and-method) for existing data. For new attempts, derive the foreground plan from the registered base plan with the six directions in the ENG-003 plan. Derive a bulk plan from that same foreground plan by setting `payload_bytes` to the registered bulk payload size. Save the exact derived JSON with the run bundle before sampling. All other EXP-002 plan fields stay as registered, including seed 42, one outstanding request, 100 warmups, 2,000 measured exchanges, 1,000 ms per exchange, and five repetitions alternating strategy order. Test every direction independently. Preserve the documented route and the separate `idle` or `loaded` condition in the pair record and the EXP-002 `--context` used by both endpoints. The EXP-002 plan schema's fixed `load` field remains `idle` for runner compatibility. The ENG-003 context supplies the actual load condition.

| Condition | Workload |
| --- | --- |
| Idle RTT | Run paired persistent and reconnect trials with 64-byte verified echoes. |
| Idle useful throughput | Run the persistent strategy with 65,536-byte verified echoes and one outstanding request. |
| Loaded RTT and useful throughput | Repeat the paired 64-byte foreground trials while one persistent bulk echo stream uses the same ordered path. Use a distinct approved private TCP endpoint and retain goodput for both streams. Verify background activity across the full foreground window using requester-side evidence. |

Use an elapsed-time supervisor on each node to stop each strategy or bulk stream after the plan's 30-second maximum. Record any forced stop as a failed attempt with its available evidence, even if the supervisor stopped the process before it could publish a manifest. Start a new independent run for each strategy. Record any loss of background overlap and exclude that run from matched idle/loaded comparisons. Run only one foreground strategy and, for loaded trials, one background stream at a time. Give the node time to return to the documented starting conditions before the next run. Record any order deviations. Keep Wi-Fi and mobile data off for the N0 phone path during the authorized route test and record the observed states.

On the requester, use an approved timestamped TCP header observation restricted to the two benchmark flows on the verified interface. Bracket the foreground window from its first connection through the last reply. Require background TCP data before and after that window, with at most 1,000 ms between background data observations across it. Record the observation method and any clock discontinuity or dropped trace data. Whole-run EXP-002 timestamps and durations leave per-exchange overlap unknown. When the requester observation cannot establish overlap, retain the attempt and mark loaded coverage unpaired.

In each direction, record requester and responder interface names/types, selected route and source address or consistently redacted label, link carrier/rate/duplex where available, known gateway, intermediate nodes and NAT, and a verified TCP exchange on the intended path. Keep interface evidence on both endpoints. In N0, distinguish direct laptop Ethernet, phone USB tethering via Acer, and phone application → Acer service over an authorized `adb reverse` tunnel. A tunnel provides evidence for that application and initiator. An Acer relay or the opposite direction requires its own approval and reachability proof. The wired runner accepts distinct non-loopback IPv4 addresses, so record loopback-facing tunnel reachability separately. The desktop stays outside workload execution and routing.

Capture endpoint CPU, RAM/swap, disk, interface byte counters and thermal readings at the same stages as the [node capture](#node-capture). Save the requester and responder manifests, actual workload and order, conditions, failed or missing attempts, and route observations. Report min/median/P95/P99/max, successive-sample jitter and verified counts from the requester. For each stream, divide verified request bytes (including warmups) by the requester manifest's duration in seconds to report whole-session application goodput in bytes/s. Record the numerator and duration. Count reply bytes separately when reporting echo data in both directions. A co-run bulk session may extend outside the foreground window. Record its overlap and use whole-session goodput to describe the run as scheduled. The one-outstanding stop-and-wait workload measures its own application goodput. Interface counters provide link-level context. A comparison requires complete verified repeats under matching workload, code/runtime, topology, endpoint route/interface and declared conditions. For idle versus loaded comparisons, the documented background stream is the planned difference. Keep tunnel, tether and Ethernet measurements in their own matched groups.

## Evidence records

Use the versioned [coverage manifests](eng-003-coverage.json) as the initial node and pair records. A node manifest records logical ID, observation status, session label, dates, source and runtime, conditions, per-workload outcomes, before/during/after observations, raw artifact references and blockers. A pair manifest records requester/responder, actual route and interfaces, workload and load profile, status and outcome per strategy/repetition, stream overlap for loaded trials, endpoint readings, raw references and blockers. Use `attempted` only after an operation starts, `measured` for a run that satisfies its measurement checks, and `blocked` with a reason for an operation that could not start. Retain attempted failures separately when adding successful repeats. A measured result can still be excluded from a comparison if its provenance or conditions differ. Keep redacted versioned summaries and artifact hashes or locations. Store raw reports in workspace-local `results/`, using new paths for each run.

For local validation, run the [CPU smoke](EXP-003.md#run-the-sequential-trial) and the bounded RAM and storage smoke from the checkout without `--node`. Check the local evidence label, verified results and repeat counts. [CPU local verification](../verification.md#exp-003-local-verification) · [Current coverage and validation](eng-003-coverage.md)

```sh
python3 -B -m scripts.eng003_resources --profile smoke \
  --output "results/$SESSION/local-resources.json"
```
