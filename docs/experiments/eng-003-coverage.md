# ENG-003 · Physical baseline coverage

On 2026-12-16, the lab had no eligible single-node CPU baseline and no measured wired direction. The authorized preparation validated the capture methods on the development workstation. The [registered workloads and capture procedure](eng-003-baselines.md) and [versioned node and pair manifests](eng-003-coverage.json) preserve the preregistered work and current blockers. Milestone 3 remains open.

## Node coverage

| Node | CPU, RAM, storage and thermal coverage | Blocker |
| --- | --- | --- |
| `acer` | Blocked. Model, resources, operating conditions and thermal sources remain unknown. | Physical inspection and compatible power are pending. |
| `toshiba` | Blocked. Model, resources, operating conditions and thermal sources remain unknown. | Physical inspection and compatible power are pending. |
| `galaxy-m31` | Blocked for ENG-003 collection. The prior phone-local survey recorded Android 12, Termux Python 3.13.13, OS-visible RAM, `/data` capacity and USB-powered battery temperatures. | Current authorization for a bounded CPU-only trial is pending. The historical resource observations describe the recorded phone-local loopback conditions. |

The prior M31 survey recorded 5,572 MiB visible RAM, 2,774 MiB available and 103.2 GiB available on `/data` after the screen-locked run. The battery sensor recorded 28.8–29.5 °C during that USB-powered run. The historical [inventory](../hardware/inventory.md#2026-12-15--galaxy-m31-usb-and-runtime) and [loopback verification](../verification.md#galaxy-m31-loopback-verification) carry the original conditions and artifact references. The physical CPU trial, RAM and storage workloads, and workload thermal changes remain pending.

## Wired path coverage

There were zero authorized attempts, zero measured directions, and six blocked directions under both idle and loaded conditions. Actual interface names, negotiated rates, source/peer routes, approved TCP reachability and endpoint readings are pending for every row. Under N0, the phone depends on the Acer USB link. The candidate paths below describe the checks to make once authorized. [Wired readiness](../hardware/inventory.md#wired-path-readiness)

| Requester → responder | Idle RTT and useful throughput | Loaded RTT and useful throughput | Candidate wired route and blocking evidence |
| --- | --- | --- | --- |
| `acer` → `toshiba` | Blocked | Blocked | Existing wired LAN. Both laptops need inspection and compatible power. Check Acer source route, Toshiba Ethernet and TCP reachability. |
| `toshiba` → `acer` | Blocked | Blocked | Existing wired LAN. Both laptops need inspection and compatible power. Confirm the Toshiba source route, Acer Ethernet and reverse TCP reachability independently. |
| `acer` → `galaxy-m31` | Blocked | Blocked | Acer-to-phone USB tether. Acer needs inspection and power. Verify the USB interfaces, route and approved TCP ingress to the phone. `adb reverse` supports the phone as application initiator. |
| `galaxy-m31` → `acer` | Blocked | Blocked | Phone-to-Acer USB tether or phone application → Acer service tunnel. Acer needs inspection and power. Tethering and IP routes are unverified. The candidate `adb reverse` test requires Acer ADB access and permission for the specific Acer service. |
| `toshiba` → `galaxy-m31` | Blocked | Blocked | Toshiba Ethernet → Acer → phone USB. Both laptops need inspection and power. The Acer forwarding path, any NAT and approved TCP access to the phone remain unverified. |
| `galaxy-m31` → `toshiba` | Blocked | Blocked | Phone USB → Acer → Toshiba Ethernet. Both laptops need inspection and power. Verify the approved Acer forwarding, any NAT and the wired return route. A phone tunnel test ending at the Acer would leave the onward Toshiba hop pending. |

The evidence supports local harness and coverage-contract checks. A physical CPU ranking, wired RTT or throughput comparison, and idle-to-loaded comparison still need verified matched trials. The [ENG-004 baseline rule](eng-003-baselines.md#cpu-reference-for-eng-004) records the requirements for a single-node candidate.

## Local validation

The Windows x64 workstation used Python 3.15.2. The CPU smoke verified 25 primes summing to 1,060, with one verified warmup and three measured reductions. The RAM and storage smoke each verified one warmup and two measurements over 1 MiB and 4 MiB respectively. The resource check also confirmed that disposable files and report staging files were removed. Injected low available RAM and a digest mismatch verified `blocked` and `failed` resource outcomes. Contract checks matched all three nodes and all six unique ordered directions to the registered plan and validated the two derived wired configurations with the existing EXP-002 plan loader. Those checks exercised plan loading with no deployed listener.

To repeat the smoke checks from the checkout, select a fresh `SESSION` and use the Python executable for the workstation. The example uses POSIX shell syntax.

```sh
SESSION=eng-003-local-check-01
python3 -B -m benchmark_harness cpu-run --plan config/cpu-prime-smoke.json \
  --output "results/$SESSION/cpu.json"
python3 -B -m scripts.eng003_resources --profile smoke \
  --output "results/$SESSION/resources.json"
python3 -B - "results/$SESSION" <<'PY'
import json
from pathlib import Path
import sys

session = Path(sys.argv[1])
cpu = json.loads((session / "cpu.json").read_text(encoding="utf-8"))
resources = json.loads((session / "resources.json").read_text(encoding="utf-8"))
for report in (cpu, resources):
    assert report["node"] is None and report["evidence_kind"] == "local-validation"
    assert report["status"] == "passed"
assert cpu["verification"]["passed"] and cpu["warmups_verified"] == 1
assert cpu["result"] == {"prime_count": 25, "prime_sum": 1060}
assert len(cpu["durations_ns"]) == 3
for name, mib in (("ram", 1), ("storage", 4)):
    record = resources["workloads"][name]
    assert record["status"] == "passed" and record["payload_bytes"] == mib * 1048576
    assert len(record["warmups"]) == 1 and len(record["measurements"]) == 2
    for sample in record["warmups"] + record["measurements"]:
        assert sample["verified"] and sample["sha256"] == record["expected_sha256"]
assert not list(session.glob("eng-003-disposable-*"))
assert not list(session.glob(".benchmark-*"))
PY
```

Raw reports are retained under the checkout's ignored `results/eng-003-local-20261216/` directory. Both record `local-validation` and the dirty worktree based on `22d7ac6eb178b40ef5223bc73713d28a3e1bb9950fb218c46d0da070f15c9ad5`. The standard Windows sandbox denied the report publisher's hard link, and both reruns succeeded through the scoped local verification permission.

| Report | Run ID | SHA-256 |
| --- | --- | --- |
| `windows-cpu.json` | `39eed053-245f-475a-9cc5-c001322b0ff6` | `25526347629291a55fb3b0dbc5e23ca53585730c84a28c05dcea0a630c30f881` |
| `windows-resources-r2.json` | `517f3b70-52c0-4843-bcb8-b8569df5de94` | `629c9ab5cb757fb42df46c6e1eed5e888b455e6c62e6c8b207410cc993d1adcc` |
