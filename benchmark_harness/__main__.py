"""Command-line entry point for benchmarks and result comparison."""

import argparse
import errno
import json
import os
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from .cpu_baseline import (
    NODES, check_cpu_result, finish_cpu_report, load_cpu_plan, new_cpu_report, run_cpu,
)
from .cpu_partition import aggregate_partitions, evaluate_partition, partition_plan
from .loopback_report import compare as compare_loopback, format_text as format_loopback_text
from .run import _unique_fields, load_config, run
from .tcp_echo import STRATEGIES
from .wired_plan import EVIDENCE_KINDS, load_context, load_plan
from .wired_report import compare
from .wired_tcp import STARTUP_TIMEOUT_MS, request, serve


def _publish_on_android(staging_path, destination):
    # Android Python can omit os.link. A no-replace rename preserves atomic publication.
    import ctypes

    destination_bytes = os.fsencode(destination)
    if b"\0" in destination_bytes:
        raise ValueError("embedded null byte in report destination")
    try:
        renameat2 = ctypes.CDLL(None, use_errno=True).renameat2
    except AttributeError as error:
        raise OSError(errno.ENOSYS, "atomic report publication requires renameat2", destination) from error

    renameat2.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint)
    renameat2.restype = ctypes.c_int
    at_fdcwd = -100
    rename_noreplace = 1
    if renameat2(at_fdcwd, os.fsencode(staging_path), at_fdcwd, destination_bytes, rename_noreplace):
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), destination)


def _publish(report, destination):
    staging_path = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=destination.parent, prefix=".benchmark-", delete=False
        ) as staging_file:
            staging_path = Path(staging_file.name)
            json.dump(report, staging_file, indent=2, allow_nan=False)
            staging_file.write("\n")
        if hasattr(sys, "getandroidapilevel"):
            _publish_on_android(staging_path, destination)
        else:
            # Linking publishes the complete file atomically and fails if the path exists.
            os.link(staging_path, destination)
    finally:
        if staging_path is not None:
            staging_path.unlink(missing_ok=True)


def _wired_trial_command(commands, name, help_text):
    command = commands.add_parser(name, help=help_text)
    command.add_argument("--plan", type=Path, required=True)
    command.add_argument("--requester", required=True, help="logical requester node ID")
    command.add_argument("--responder", required=True, help="logical responder node ID")
    command.add_argument("--repetition", type=int, required=True, help="1-based repetition in the plan")
    command.add_argument("--strategy", choices=STRATEGIES, required=True)
    command.add_argument("--address", required=True, help="numeric IPv4 address of the responder")
    command.add_argument("--port", type=int, required=True)
    command.add_argument("--evidence-kind", choices=("loopback", "real-hardware"), default="loopback")
    command.add_argument("--context", type=Path, help="JSON with topology, path_evidence and conditions")
    command.add_argument("--output", type=Path, required=True)
    return command


def _ready(address, port):
    print(json.dumps({"status": "ready", "address": address, "port": port}), flush=True)


def _wired_trial(args, plan):
    options = {
        "direction": [args.requester, args.responder],
        "repetition": args.repetition,
        "strategy": args.strategy,
        "address": args.address,
        "port": args.port,
        "evidence_kind": args.evidence_kind,
        "context": load_context(args.context, args.evidence_kind),
    }
    if args.command == "wired-serve":
        return serve(plan, **options, peer_address=args.peer_address,
                     startup_timeout_ms=args.startup_timeout_ms, ready=_ready)
    return request(plan, **options, source_address=args.source_address)


def _blocked_directions(entries):
    blocked = {}
    for requester, responder, reason in entries:
        direction = (requester, responder)
        if direction in blocked:
            raise ValueError(f"duplicate blocked direction {requester} -> {responder}")
        blocked[direction] = reason
    return blocked


def _cpu_partition_trial(args, plan):
    partitions = partition_plan(plan["limit"], args.partitions)
    report = new_cpu_report(plan, "partitioned")
    if args.results is None:
        records = [evaluate_partition(partition) for partition in partitions]
    else:
        with args.results.open(encoding="utf-8") as stream:
            records = json.load(stream, object_pairs_hook=_unique_fields)

    report.update(partition_plan=partitions, partition_results=records)
    try:
        result = aggregate_partitions(partitions, records)
    except ValueError as error:
        report["errors"].append({"phase": "aggregation", "type": "InvalidPartitions", "message": str(error)})
        return finish_cpu_report(report, None)

    check_cpu_result(report, result, "aggregation")
    return finish_cpu_report(report, result)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m benchmark_harness")
    commands = parser.add_subparsers(dest="command", required=True)
    loopback = commands.add_parser("run", help="run EXP-001 on IPv4 loopback")
    loopback.add_argument("--config", type=Path, required=True)
    loopback.add_argument("--output", type=Path, required=True)
    loopback_comparison = commands.add_parser("loopback-compare", help="compare saved EXP-001 runs")
    loopback_comparison.add_argument("runs", nargs="+", help="EXP-001 run reports")
    loopback_comparison.add_argument("--format", choices=("text", "json"), default="text")
    responder = _wired_trial_command(commands, "wired-serve", "serve one EXP-002 trial")
    responder.add_argument("--peer-address", help="expected requester IPv4 address (required for real-hardware)")
    responder.add_argument("--startup-timeout-ms", type=int, default=STARTUP_TIMEOUT_MS)
    requester = _wired_trial_command(commands, "wired-request", "measure one EXP-002 trial")
    requester.add_argument("--source-address", help="requester IPv4 address (required for real-hardware)")
    comparison = commands.add_parser("wired-compare", help="compare paired EXP-002 requester manifests")
    comparison.add_argument("--plan", type=Path, required=True)
    comparison.add_argument("--evidence-kind", choices=EVIDENCE_KINDS, required=True)
    comparison.add_argument("--output", type=Path, required=True)
    comparison.add_argument("--blocked", action="append", nargs=3, default=[],
                            metavar=("REQUESTER", "RESPONDER", "REASON"))
    comparison.add_argument("runs", type=Path, nargs="*", help="EXP-002 requester manifests")
    cpu = commands.add_parser("cpu-run", help="measure the EXP-003 sequential CPU workload")
    cpu.add_argument("--plan", type=Path, required=True)
    cpu.add_argument("--node", choices=NODES, help="logical lab node ID when running on that node")
    cpu.add_argument("--output", type=Path, required=True)
    partitions = commands.add_parser(
        "cpu-partition", help="verify the EXP-003 reduction across local partitions",
    )
    partitions.add_argument("--plan", type=Path, required=True)
    partitions.add_argument("--partitions", type=int, required=True)
    partitions.add_argument("--results", type=Path, help="JSON array of saved partition results to verify")
    partitions.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)

    try:
        if args.command == "loopback-compare":
            report = compare_loopback(args.runs)
            if args.format == "json":
                print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
            else:
                print(format_loopback_text(report))
            return 0

        if args.command == "run":
            config = load_config(args.config)
        elif args.command in ("cpu-run", "cpu-partition"):
            config = load_cpu_plan(args.plan)
        else:
            config = load_plan(args.plan)
        if os.path.lexists(args.output):
            raise FileExistsError(f"output already exists: {args.output}")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        if args.command == "run":
            report = run(config)
        elif args.command == "cpu-run":
            report = run_cpu(config, node=args.node)
        elif args.command == "cpu-partition":
            report = _cpu_partition_trial(args, config)
        elif args.command == "wired-compare":
            report = compare(config, args.runs, evidence_kind=args.evidence_kind,
                             blocked=_blocked_directions(args.blocked))
        else:
            report = _wired_trial(args, config)
        _publish(report, args.output)
    except (OSError, ValueError) as exc:
        print(f"benchmark: {exc}", file=sys.stderr)
        return 2

    if args.command == "wired-compare":
        print(f"{report['status']} {args.output}")
        return 0
    for error in report["errors"]:
        print(f"benchmark: {error['phase']}: {error['type']}: {error['message']}", file=sys.stderr)
    print(f"{report['status']} {report['run_id']} {args.output}")
    return 0 if report["verification"]["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
