"""Stage and time one bounded EXP-003 comparison attempt from its coordinator."""

import argparse
import ipaddress
import json
import platform
import shlex
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import monotonic_ns
from uuid import uuid4

from benchmark_harness import __version__
from benchmark_harness.__main__ import _publish
from benchmark_harness.cpu_baseline import (
    NODES, PLAN_LIMITS, check_cpu_result, finish_cpu_report, load_cpu_plan, new_cpu_report,
)
from benchmark_harness.cpu_partition import aggregate_partitions, evaluate_partition, partition_plan
from benchmark_harness.run import _source, _unique_fields
from benchmark_harness.wired_plan import load_context


STEP_TIMEOUT_SECONDS = 60
RESULTS = Path(__file__).resolve().parents[1] / "results"


def _read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=_unique_fields)


def _result_directory(path):
    directory = path.resolve()
    if directory == RESULTS or not directory.is_relative_to(RESULTS):
        raise ValueError("run and worker directories must be inside the checkout's results directory")
    return directory


def _worker(args):
    directory = _result_directory(args.directory)
    if args.action == "stage":
        assignment = json.load(sys.stdin, object_pairs_hook=_unique_fields)
        limit = assignment["limit"]
        minimum, maximum = PLAN_LIMITS["limit"]
        if type(limit) is not int or not minimum <= limit <= maximum:
            raise ValueError("worker limit is outside the CPU plan bounds")
        plan = partition_plan(limit, assignment["partitions"])
        if assignment["partition"] not in plan:
            raise ValueError("worker assignment is outside the partition plan")
        directory.mkdir(parents=True)
        environment = {"python_version": platform.python_version(), "os": platform.system(),
                       "machine": platform.machine(), "runner_version": __version__}
        _publish({"assignment": assignment, "source": _source(), "environment": environment},
                 directory / "assignment.json")
    elif args.action == "execute":
        job = _read(directory / "assignment.json")
        execution_source = _source()
        start = monotonic_ns()
        record = evaluate_partition(job["assignment"]["partition"])
        elapsed = monotonic_ns() - start
        _publish({**job, "execution_source": execution_source, "execution_ns": elapsed, "record": record},
                 directory / "worker.json")
    else:
        sys.stdout.buffer.write((directory / "worker.json").read_bytes())


def _wired_address(value):
    address = ipaddress.IPv4Address(value)
    if not address.is_private or address.is_loopback or address.is_unspecified or address.is_multicast:
        raise ValueError("a peer requires a private, non-loopback wired IPv4 address")
    return address


def _targets(args, run_id):
    worker_command = ["-B", "-m", "scripts.cpu_comparison", "worker"]
    local = [sys.executable, *worker_command]
    if args.coordinator is None:
        nodes = [f"local-{index}" for index in range(1, (args.local_workers or 1) + 1)]
        return {node: ([*local], args.output / node) for node in nodes}

    targets = {args.coordinator: (local, args.output / args.coordinator)}
    for node, destination, source, port, checkout in args.peer:
        user, separator, ip = destination.rpartition("@")
        if (node not in NODES or node in targets or not separator or not user
                or _wired_address(ip) == _wired_address(source)
                or not port.isdecimal() or not 1 <= int(port) <= 65535
                or not checkout.startswith("/")):
            raise ValueError("each peer requires a distinct node, user@wired-IP, source-IP, port and absolute checkout")
        ssh = [
            "ssh", "-F", "none", "-T", "-b", source, "-p", port,
            "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
            "-o", f'UserKnownHostsFile="{args.known_hosts.resolve()}"',
            "-o", "GlobalKnownHostsFile=none", "-o", "UpdateHostKeys=no",
            "-o", "ClearAllForwardings=yes", "-o", "ForwardAgent=no", "-o", "ConnectTimeout=5",
            "-l", user, "--", ip,
        ]
        command = f"cd {shlex.quote(checkout)} && {shlex.join(['python3', *worker_command])}"
        targets[node] = (ssh + [command], Path("results", "eng-004-workers", run_id, node))
    return targets


def _invoke(target, action, assignment):
    command, directory = target
    options = [action, "--directory", directory.as_posix()]
    if command[0] == "ssh":
        command = [*command[:-1], f"{command[-1]} {shlex.join(options)}"]
    else:
        command = [*command, *options]
    body = json.dumps(assignment).encode("utf-8") if action == "stage" else b""
    return subprocess.run(
        command, input=body, capture_output=True, check=True, timeout=STEP_TIMEOUT_SECONDS,
    ).stdout


def _phase(executor, action, targets, assignments, report):
    pending = {node: executor.submit(_invoke, target, action, assignments[node])
               for node, target in targets.items()}
    completed = {}
    for node, work in pending.items():
        try:
            completed[node] = work.result()
        except (OSError, subprocess.SubprocessError) as error:
            detail = error.stderr if isinstance(error, subprocess.CalledProcessError) else None
            # Keep the tool diagnostic in private results without duplicating the command line.
            message = detail.decode("utf-8", errors="replace").strip() if detail else type(error).__name__
            report["errors"].append({"phase": action, "node": node, "message": message})
    report["coverage"][action] = list(completed)
    return completed


def _aggregate(plan, assignments, workers, report, output):
    records = []
    for node, data in workers.items():
        worker = json.loads(data, object_pairs_hook=_unique_fields)
        if worker["assignment"] != assignments[node]:
            raise ValueError(f"worker {node} returned the wrong assignment")
        if report["evidence_kind"] == "real-hardware":
            if worker["source"] != report["source"] or worker["execution_source"] != report["source"]:
                raise ValueError(f"worker {node} source differs from the coordinator")
        if any(worker["record"][key] != value for key, value in assignments[node]["partition"].items()):
            raise ValueError(f"worker {node} returned the wrong partition")
        _publish(worker, output / f"{node}-worker.json")
        records.append(worker["record"])
    return aggregate_partitions(plan, records)


def _run(args):
    start = monotonic_ns()
    args.output = _result_directory(args.output)
    if args.coordinator is None and (args.peer or args.context is not None or args.known_hosts is not None):
        raise ValueError("physical context and peers require --coordinator")
    context = None
    if args.coordinator is not None:
        context = load_context(args.context, "real-hardware")
        if args.peer and (args.known_hosts is None or not args.known_hosts.is_file()):
            raise ValueError("wired peers require an existing pinned --known-hosts file")

    cpu_plan = load_cpu_plan(args.plan)
    count = cpu_plan["warmups" if args.trial == "warmup" else "repetitions"]
    if not 1 <= args.repetition <= count:
        raise ValueError(f"{args.trial} repetition must be between 1 and {count}")
    report = new_cpu_report(cpu_plan, "end-to-end", node=args.coordinator)
    if args.coordinator is not None and (not report["source"]["commit"] or report["source"]["worktree_dirty"] is not False):
        raise ValueError("the physical coordinator requires a clean Git revision")
    targets = _targets(args, report["run_id"])
    cpu_partitions = partition_plan(cpu_plan["limit"], len(targets))
    assignments = {
        node: {"run_id": report["run_id"], "node": node, "limit": cpu_plan["limit"],
               "partitions": len(targets), "partition": partition}
        for node, partition in zip(targets, cpu_partitions)
    }
    args.output.mkdir(parents=True)
    report.update(
        comparison="ENG-004", context=context, participants=list(targets), partition_plan=cpu_partitions,
        trial=args.trial, repetition=args.repetition, coverage={},
        transport="wired-ssh" if args.peer else "local-files-and-pipes", durations_ns={},
        step_timeout_seconds=STEP_TIMEOUT_SECONDS,
    )
    timings = report["durations_ns"]
    boundary = monotonic_ns()
    timings["preparation"] = boundary - start
    result = None
    with ThreadPoolExecutor(max_workers=len(targets)) as executor:
        for action, phase in [("stage", "outbound_transfer"), ("execute", "execution"),
                              ("collect", "inbound_transfer")]:
            workers = _phase(executor, action, targets, assignments, report)
            now = monotonic_ns()
            timings[phase] = now - boundary
            boundary = now
            if report["errors"] and action != "collect":
                break
        else:
            try:
                result = _aggregate(cpu_partitions, assignments, workers, report, args.output)
                if check_cpu_result(report, result, "aggregation") and not report["errors"]:
                    _publish(result, args.output / "result.json")
            except (KeyError, OSError, TypeError, ValueError) as error:
                report["errors"].append({"phase": "aggregation", "message": str(error)})
            now = monotonic_ns()
            timings["aggregation"] = now - boundary
            boundary = now
    # Capture executor shutdown separately so all timed intervals sum to total.
    end = monotonic_ns()
    timings.update(teardown=end - boundary, end_to_end=end - start)
    report["units"] = {"durations_ns": "ns", "execution_ns": "ns"}
    _publish(finish_cpu_report(report, result), args.output / "manifest.json")
    return 0 if report["verification"]["passed"] else 1


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m scripts.cpu_comparison")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="stage, execute and verify one comparison attempt")
    run.add_argument("--plan", type=Path, required=True)
    run.add_argument("--output", type=Path, required=True, help="fresh run directory")
    run.add_argument("--trial", choices=("warmup", "measured"), default="measured")
    run.add_argument("--repetition", type=int, required=True)
    mode = run.add_mutually_exclusive_group()
    mode.add_argument("--local-workers", choices=(1, 2, 3), type=int)
    mode.add_argument("--coordinator", choices=NODES, help="physical node running this command")
    run.add_argument("--context", type=Path, help="JSON with approved topology, path evidence and conditions")
    run.add_argument("--known-hosts", type=Path, help="private file with confirmed peer host keys")
    run.add_argument("--peer", action="append", nargs=5, default=[],
                     metavar=("NODE", "USER@IP", "SOURCE_IP", "PORT", "CHECKOUT"))
    worker = commands.add_parser("worker", help="internal staged worker invoked by the coordinator")
    worker.add_argument("action", choices=("stage", "execute", "collect"))
    worker.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        return _run(args) if args.command == "run" else _worker(args)
    except (KeyError, OSError, TypeError, ValueError) as error:
        print(f"cpu comparison: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
