# ENG-000 verification

## Commands and outcomes

| Executed command | Observed outcome |
| --- | --- |
| `rtk proxy python3 --version` | Python 3.14.10 on Linux x86-64. |
| `rtk proxy sh -n scripts/verify.sh` | Shell syntax check passed. |
| `rtk proxy sh scripts/verify.sh` | In the default sandbox, four tests passed and the live test skipped because IPv4 socket creation returned `EPERM`. With permission to use loopback, all five tests passed. Failure-path tests use injected errors and fixture samples. |
| `rtk proxy python3 -B -m benchmark_harness run --config config/loopback-tcp.json --output results/eng-000-loopback.json` | Exit 0 with two successful TCP loopback strategies. An artifact check verified the label, configuration, result status, sample counts, and digest. |
| `rtk proxy git diff --check HEAD` | Tracked diff check passed. New files were checked separately for whitespace and relative documentation links. The moved context matched the original Git blob. |

Additional local Python checks verified the artifact digest, relative links and anchors across 15 Markdown files, Python 3.11 syntax across five files, and the workflow YAML and matrix. The [workflow](../.github/workflows/verify.yml) is configured to run the same script on Python 3.11 and 3.14. This historical worktree check exercised Python 3.14.10. Hosted verification of a later revision is recorded below.

## Local run artifact

- File `results/eng-000-loopback.json`, retained in the local checkout. SHA-256 `b6209947f57498f262c875a4d405c98634738aa59bd968f0869676b59e39cff6`.
- Run `540e436e-daab-4258-8140-cd0bb1a41ff1` at `2026-12-13T20:48:44Z`. [EXP-001](experiments/EXP-001.md) used 64-byte echoes, 10 warm-up requests per strategy, and one outstanding request. All measured replies passed byte verification.
- Source was the worktree based on `5f2cf1ba235304e0001eb7f8ca1fbda4eeaabe97c500fe4be5ffbc2e6a9d66b1` with local changes. The artifact records `worktree_dirty: true` and runner version `0.1.0`.

| Loopback strategy | Samples | P50 (µs) | P95 (µs) | P99 (µs) |
| --- | ---: | ---: | ---: | ---: |
| Persistent baseline | 100 | 26.36 | 37.12 | 59.92 |
| Connect for each echo | 100 | 123.67 | 138.11 | 141.76 |

These timings describe one localhost run in fixed strategy order. The actual wired path, Android runtime, and physical node capacity remain open. The [field survey](../tasks/ENG-001.md) is the next task, pending physical availability and access.

## Published snapshot verification

The following checks ran at `0b1c360c88510171bbfcc4cc42dffb81cf7511357a9ddaea487ec2df58514ad5` on `codex/cloud-harness`.

| Environment | Verified outcome |
| --- | --- |
| GitHub Actions | The [push workflow](https://github.com/HenriqueMichelini/michelinix/actions/runs/49182412141) passed all five tests in both Ubuntu 24.04 jobs, on Python 3.11 and 3.14. Both jobs exercised live IPv4 loopback. |
| Default Codex Cloud | Standard HTTPS Git verified the exact commit in a clean checkout. `sh scripts/cloud-install.sh` and `CI=true rtk proxy sh scripts/verify.sh` passed on Linux with Python 3.12.14, including live IPv4 loopback. The [smoke test](https://chatgpt.com/local/6b1f31aa-8518-83e8-846c-5374781f502b) ran in the Default environment. |

These runs verified the harness function. The home cluster remains unmeasured.

## Clean local foundation verification

A clean checkout of `ac8013cd37f29851d8c690c9cf7c3f4b22624302d0742d98c7c8d9faf3103601` passed all five tests with `CI=true rtk proxy sh scripts/verify.sh` on Linux x86-64 with Python 3.14.10 and IPv4 loopback permission. The CLI then ran EXP-001 with `config/loopback-tcp.json` and retained both sets of 100 verified samples in `results/eng-000-foundation-loopback.json` in the Local workspace.

- Run `620626ce-e314-4794-93d9-c74a05a1dba4` at `2026-12-14T00:32:43Z`.
- Artifact SHA-256 `676a9d61a966dbb22f27623f5405badbccbf20025aa90567aa9793a7aa958c96`.
- The artifact reports `worktree_dirty: false`. The configuration, evidence label, payload digest, sample counts, percentiles, jitter, and passing result were checked. The original dirty-worktree artifact remains a separate run.

## Galaxy M31 loopback verification

On 2026-12-15, the Android 12 phone ran the CLI with Termux Python 3.13.13. The CLI saved a failed reconnect trial and returned exit 1. Repeating the command with the same destination returned exit 2 and preserved the report byte for byte. The matched 30-minute, USB-powered persistent runs verified all 1,800 echoes in each screen condition. The [field inventory](hardware/inventory.md#2026-12-15--galaxy-m31-usb-and-runtime) records the conditions and measurements. The Acer–M31 wired path remains untested.

The phone used a worktree snapshot based on `74171cd` with local harness changes. Its archive, `results/m31-soak/michelinix-termux.tar.gz`, has SHA-256 `518065d4ca48ae76c45f4593731cbe629e8cd4445f9b9c77b423d95f6a1d2d03`. The raw reports remain in the local checkout under `results/m31-soak/`.

| Report | SHA-256 |
| --- | --- |
| `cli-android.json` | `99ded802623955da4b1ca3781d9e0f5acde1541db97b6253d64e73e69bff8d30` |
| `screen-off.json` | `83ed51d83aba717e28a312f885144c9f9c2eca7011206f848ecf293c0db31bff` |
| `screen-on.json` | `edcadb93722f62fc856d1bb89b4f46022a8773c9f3e148e7ad40e0ba4c3141c6` |

## EXP-003 local verification

On 2026-12-16, the CPU benchmark and partition commands ran on Linux x86-64 with Python 3.14.10. An independent Sieve of Eratosthenes verified both plans' expected results. The checkout was based on `f9d715bba77f47aef30ed7c5640e3a6495fb769a4840f34f8880db4b117f6a9b`, and the reports record `worktree_dirty: true`. All runs used `local-validation` evidence. [EXP-003 specification](experiments/EXP-003.md)

| Check | Observed outcome |
| --- | --- |
| `cpu-run` with the smoke plan, twice | Both runs verified 25 primes summing to 1,060 and recorded three measured durations after one warmup. |
| `cpu-run` with the CPU trial plan | Verified 17,984 primes summing to 1,709,600,813 and recorded five measured durations after two warmups. |
| `cpu-run` with an incorrect expected sum | Returned exit 1 and recorded the reference mismatch with the observed result. |
| `cpu-partition` with one partition, three uneven partitions, and reversed three-partition records | All three runs matched the sequential smoke result. |
| `cpu-partition` with missing, duplicate, unexpected, overlapping, and corrupted records | Each returned exit 1 and saved the specific failure. A changed result with a recomputed digest also failed the aggregate reference check. |

The 13 reports are in `results/exp003-local-20261216/`. `summary.json` records exact commands, run IDs and outcomes. `source-overlay.tar.gz` contains the tested code, plans and tests to overlay on the base commit. The SHA-256 of `SHA256SUMS`, which covers the overlay, reports and replay inputs, is `51d4114db86ceb9c3408e15d1d58a4dbfd3ee5781292df65f772d99c605ab4ff`.

Node CPU measurements and wired performance comparisons remain pending under [ENG-003](../tasks/ENG-003.md) and [ENG-004](../tasks/ENG-004.md).
