"""Command-line entry point for local benchmarks."""

import argparse
import json
import os
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from .run import load_config, run


def _publish(report, destination):
    staging_path = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=destination.parent, prefix=".benchmark-", delete=False
        ) as staging_file:
            staging_path = Path(staging_file.name)
            json.dump(report, staging_file, indent=2, allow_nan=False)
            staging_file.write("\n")
        # Linking publishes the complete file atomically and fails if the path exists.
        os.link(staging_path, destination)
    finally:
        if staging_path is not None:
            staging_path.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m benchmark_harness")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("run", help="run the loopback TCP echo experiment")
    command.add_argument("--config", type=Path, required=True)
    command.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)

    try:
        config = load_config(args.config)
        if os.path.lexists(args.output):
            raise FileExistsError(f"output already exists: {args.output}")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        report = run(config)
        _publish(report, args.output)
    except (OSError, ValueError) as exc:
        print(f"benchmark: {exc}", file=sys.stderr)
        return 2

    for error in report["errors"]:
        print(f"benchmark: {error['phase']}: {error['type']}: {error['message']}", file=sys.stderr)
    print(f"{report['status']} {report['run_id']} {args.output}")
    return 0 if report["verification"]["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
