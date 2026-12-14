"""Print a compact, source-linked brief for a task contract."""

import argparse
from pathlib import Path

from scripts.repo_lint import ROOT, TASK_FIELDS, TASK_ID, local_task_links, markdown_lines, task_metadata


def read_contract(root, task):
    path = Path("tasks") / f"{task}.md"
    fields, sections = task_metadata(markdown_lines(root / path))
    for field in TASK_FIELDS:
        if len(fields.get(field, ())) != 1 or not fields[field][0]:
            raise ValueError(f"{path}: expected one nonempty {field} field")
    return path, {field: fields[field][0] for field in TASK_FIELDS}, sections


def task_brief(root, task):
    if not TASK_ID.fullmatch(task):
        raise ValueError("task ID must use ENG-NNN")

    path, fields, sections = read_contract(root, task)
    lines = [f"# {task}", f"Contract: {path.as_posix()}"]
    lines.extend(f"{field}: {value}" for field, value in fields.items())
    dependencies = dict.fromkeys(local_task_links(fields["Dependencies"]))
    if dependencies:
        lines.append("\n## Linked task status")
    for dependency in dependencies:
        source, upstream, _ = read_contract(root, dependency)
        lines.append(f"- {dependency}: {upstream['Status']} ({upstream['Execution']}) · {source.as_posix()}")
    for section in ("Objective", "Constraints", "Closure"):
        if sections.get(section):
            lines.extend((f"\n## {section}", *sections[section]))
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", metavar="ENG-NNN")
    args = parser.parse_args(argv)
    try:
        print(task_brief(ROOT, args.task))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
