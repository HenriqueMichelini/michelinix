"""Run the bounded RAM and disposable-file workloads registered for ENG-003."""

import argparse
import hashlib
import json
import os
import platform
import shutil
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import monotonic_ns
from uuid import uuid4

from benchmark_harness import __version__
from benchmark_harness.__main__ import _publish
from benchmark_harness.cpu_baseline import NODES
from benchmark_harness.run import _source, _unique_fields


ROOT = Path(__file__).resolve().parents[1]
PLAN_PATH = ROOT / "config" / "eng-003-baseline-plan.json"
MIB = 1_048_576
RESERVE_MIB = 256


def _utc_now():
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _load_profile(profile):
    with PLAN_PATH.open(encoding="utf-8") as stream:
        plan = json.load(stream, object_pairs_hook=_unique_fields)
    if plan["schema_version"] != 1 or plan["task_id"] != "ENG-003":
        raise ValueError("expected the ENG-003 version 1 plan")
    settings = plan["local_resources"]
    selected = settings["profiles"][profile]
    memory_cap, storage_cap, repetition_cap = (1, 4, 2) if profile == "smoke" else (16, 32, 5)
    limits = {
        "memory_mib": (1, memory_cap),
        "storage_mib": (1, storage_cap),
        "warmups": (0, 1),
        "repetitions": (1, repetition_cap),
    }
    if selected.keys() != limits.keys():
        raise ValueError("unexpected resource profile fields")
    for name, (minimum, maximum) in limits.items():
        value = selected[name]
        if type(value) is not int or not minimum <= value <= maximum:
            raise ValueError(f"{name} must be between {minimum} and {maximum}")
    seed = settings["seed"]
    if settings["block_bytes"] != MIB or type(seed) is not int or not 0 <= seed < 2**64:
        raise ValueError("expected 1 MiB blocks and an unsigned 64-bit seed")
    return {"block_bytes": MIB, "seed": seed, **selected}


def _expected_digest(block, blocks):
    digest = hashlib.sha256()
    for _ in range(blocks):
        digest.update(block)
    return digest.hexdigest()


def _memory_trial(block, blocks, _directory):
    started = monotonic_ns()
    buffer = bytearray(len(block) * blocks)
    for offset in range(0, len(buffer), len(block)):
        buffer[offset:offset + len(block)] = block
    filled = monotonic_ns()
    digest = hashlib.sha256(buffer).hexdigest()
    finished = monotonic_ns()
    return {"allocate_and_fill_ns": filled - started, "read_and_hash_ns": finished - filled}, digest


def _storage_trial(block, blocks, directory):
    with NamedTemporaryFile(dir=directory, prefix="eng-003-disposable-", mode="w+b") as scratch:
        started = monotonic_ns()
        for _ in range(blocks):
            scratch.write(block)
        scratch.flush()
        os.fsync(scratch.fileno())
        synced = monotonic_ns()
        scratch.seek(0)
        digest = hashlib.file_digest(scratch, "sha256").hexdigest()
        finished = monotonic_ns()
    return {"write_and_fsync_ns": synced - started, "reread_and_hash_ns": finished - synced}, digest


def _mem_available_bytes():
    with Path("/proc/meminfo").open(encoding="ascii") as stream:
        for line in stream:
            if line.startswith("MemAvailable:"):
                value, unit = line.split()[1:]
                if unit == "kB":
                    return int(value) * 1024
    raise ValueError("MemAvailable could not be read in kB")


def _measure(trial, config, directory, resource, profile, block):
    size_key = {"ram": "memory_mib", "storage": "storage_mib"}[resource]
    blocks = config[size_key]
    amount = blocks * MIB
    expected = _expected_digest(block, blocks)
    record = {"payload_bytes": amount, "expected_sha256": expected, "warmups": [], "measurements": []}
    if resource == "ram" and profile == "smoke":
        record["preflight"] = {"method": "bounded 1 MiB local fixture", "available_bytes": None}
    else:
        method = "MemAvailable" if resource == "ram" else "filesystem free bytes"
        minimum = amount + RESERVE_MIB * MIB
        try:
            available = _mem_available_bytes() if resource == "ram" else shutil.disk_usage(directory).free
        except (OSError, ValueError) as error:
            return {**record, "status": "blocked", "reason": str(error),
                    "preflight": {"method": method, "available_bytes": None, "minimum_bytes": minimum}}
        record["preflight"] = {"method": method, "available_bytes": available, "minimum_bytes": minimum}
        if available < minimum:
            return {**record, "status": "blocked", "reason": "available bytes below the preflight minimum"}

    phases = (("warmups", config["warmups"]), ("measurements", config["repetitions"]))
    for phase, count in phases:
        for repetition in range(1, count + 1):
            try:
                timings, digest = trial(block, blocks, directory)
            except (MemoryError, OSError) as error:
                return {**record, "status": "failed", "reason": f"{phase} {repetition}: {type(error).__name__}: {error}"}
            verified = digest == expected
            record[phase].append({"repetition": repetition, **timings, "sha256": digest, "verified": verified})
            if not verified:
                return {**record, "status": "failed", "reason": f"{phase} {repetition}: SHA-256 mismatch"}
    return {**record, "status": "passed"}


def _run(profile, node, output):
    config = _load_profile(profile)
    block = hashlib.shake_256(config["seed"].to_bytes(8, "big")).digest(config["block_bytes"])
    report = {
        "schema_version": 1,
        "task_id": "ENG-003",
        "run_id": str(uuid4()),
        "evidence_kind": "local-validation" if node is None else "real-hardware",
        "plan": PLAN_PATH.relative_to(ROOT).as_posix(),
        "profile": profile,
        "node": node,
        "config": config,
        "units": {"time": "ns", "size": "bytes"},
        "source": _source(),
        "environment": {"python_version": platform.python_version(), "os": platform.system(),
                        "machine": platform.machine(), "runner_version": __version__},
        "started_at_utc": _utc_now(),
    }
    report["workloads"] = {
        name: _measure(trial, config, output.parent, name, profile, block)
        for name, trial in (("ram", _memory_trial), ("storage", _storage_trial))
    }
    report["finished_at_utc"] = _utc_now()
    report["status"] = "passed" if all(run["status"] == "passed" for run in report["workloads"].values()) else "partial"
    _publish(report, output)
    return report["status"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", required=True, choices=("smoke", "field"))
    parser.add_argument("--node", choices=NODES)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if (args.profile == "field") != (args.node is not None):
        parser.error("field requires a logical --node, and smoke uses the development host")
    try:
        output = args.output.resolve()
        if not output.is_relative_to(ROOT / "results") or output == ROOT / "results":
            raise ValueError("output must be inside the checkout's results directory")
        if args.output.is_symlink() or os.path.lexists(output):
            raise FileExistsError(f"output already exists: {args.output}")
        output.parent.mkdir(parents=True, exist_ok=True)
        status = _run(args.profile, args.node, output)
    except (KeyError, OSError, TypeError, ValueError) as error:
        parser.exit(2, f"{error}\n")
    print(f"{status} {output}")
    return 0 if status == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
