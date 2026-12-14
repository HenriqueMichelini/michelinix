# ENG-000 verification

## Commands and outcomes

| Executed command | Observed outcome |
| --- | --- |
| `rtk proxy python3 --version` | Python 3.14.10 on Linux x86-64. |
| `rtk proxy sh -n scripts/verify.sh` | Shell syntax check passed. |
| `rtk proxy sh scripts/verify.sh` | In the default sandbox, four tests passed and the live test skipped because IPv4 socket creation returned `EPERM`. With permission to use loopback, all five tests passed. Failure-path tests use injected errors and fixture samples. |
| `rtk proxy python3 -B -m benchmark_harness run --config config/loopback-tcp.json --output results/eng-000-loopback.json` | Exit 0 with two successful TCP loopback strategies. An artifact check verified the label, configuration, result status, sample counts, and digest. |
| `rtk proxy git diff --check HEAD` | Tracked diff check passed. New files were checked separately for whitespace and relative documentation links. The moved context matched the original Git blob. |

Additional local Python checks verified the artifact digest, relative links and anchors across 15 Markdown files, Python 3.11 syntax across five files, and the workflow YAML and matrix. The [workflow](../.github/workflows/verify.yml) is configured to run the same script on Python 3.11 and 3.14. This worktree check exercised Python 3.14.10. No hosted CI run was observed.

## Local run artifact

- File `results/eng-000-loopback.json`, retained in the local checkout. SHA-256 `b6209947f57498f262c875a4d405c98634738aa59bd968f0869676b59e39cff6`.
- Run `540e436e-daab-4258-8140-cd0bb1a41ff1` at `2026-12-13T20:48:44Z`. [EXP-001](experiments/EXP-001.md) used 64-byte echoes, 10 warm-up requests per strategy, and one outstanding request. All measured replies passed byte verification.
- Source was the worktree based on `5f2cf1ba235304e0001eb7f8ca1fbda4eeaabe97c500fe4be5ffbc2e6a9d66b1` with local changes. The artifact records `worktree_dirty: true` and runner version `0.1.0`.

| Loopback strategy | Samples | P50 (µs) | P95 (µs) | P99 (µs) |
| --- | ---: | ---: | ---: | ---: |
| Persistent baseline | 100 | 26.36 | 37.12 | 59.92 |
| Connect for each echo | 100 | 123.67 | 138.11 | 141.76 |

These timings describe one localhost run in fixed strategy order. The actual wired path, Android runtime, and physical node capacity remain open. The [field survey](../tasks/ENG-001.md) is the next task, pending physical availability and access.

## Change inventory

| Area | Files |
| --- | --- |
| Entry points | `README.md`, `AGENTS.md`, `.gitignore` |
| Context and decisions | Moved `PROJECT_CONTEXT.md` to `docs/PROJECT_CONTEXT.md`. Added `docs/architecture.md`, `docs/decisions/0001-local-harness.md`, `docs/hardware/inventory.md`, and this validation record. |
| Work contracts | `tasks/README.md`, `tasks/TEMPLATE.md`, `tasks/ENG-000.md` through `tasks/ENG-004.md` |
| Experiments | `docs/experiments/EXP-001.md`, `docs/experiments/EXP-002.md`, `config/loopback-tcp.json` |
| Runner | `benchmark_harness/__init__.py`, `benchmark_harness/__main__.py`, `benchmark_harness/run.py`, `benchmark_harness/tcp_echo.py` |
| Verification | `scripts/verify.sh`, `tests/test_benchmark_cli.py`, `.github/workflows/verify.yml` |
