"""Validate the structure of a Michelinix repository issue."""

import argparse
import json
from pathlib import Path
import re
import sys

from scripts.repo_lint import HEADING, unfenced_markdown_lines


REQUIRED_SECTIONS = (
    "Objective",
    "Scope",
    "Dependencies",
    "Acceptance criteria",
    "Validation and evidence",
)


def missing_sections(body):
    content = re.sub(r"<!--.*?-->", "", body, flags=re.DOTALL)
    populated = set()
    section = None
    for _, line in unfenced_markdown_lines(content.splitlines()):
        heading = HEADING.match(line)
        if heading:
            level, title = heading.groups()
            if len(level) <= 3:
                section = title if len(level) >= 2 else None
            continue
        if section and line.strip() not in {"", "_No response_"}:
            populated.add(section)
    return [title for title in REQUIRED_SECTIONS if title not in populated]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sources = parser.add_mutually_exclusive_group(required=True)
    sources.add_argument("--body-file", type=Path, help="Markdown issue body")
    sources.add_argument("--event-file", type=Path, help="GitHub issue event JSON")
    args = parser.parse_args()

    if args.body_file is not None:
        body = args.body_file.read_text(encoding="utf-8")
    else:
        event = json.loads(args.event_file.read_text(encoding="utf-8"))
        body = event["issue"]["body"] or ""

    missing = missing_sections(body)
    if missing:
        print("Missing or empty issue sections: " + ", ".join(missing), file=sys.stderr)
        return 1
    print("Issue contract sections are present.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
