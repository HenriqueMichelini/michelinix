"""Check repository contracts that can be evaluated from a checkout."""

import argparse
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

from benchmark_harness import __version__


ROOT = Path(__file__).resolve().parents[1]
TASK_ID = re.compile(r"\bENG-[0-9]{3}\b")
TASK_FIELDS = ("Phase", "Status", "Execution", "Dependencies")
TASK_SECTIONS = (
    "Objective", "Scope", "Constraints", "Acceptance criteria", "Validation", "Expected evidence", "Closure",
)
TASK_STATUSES = ("planned", "in_progress", "blocked", "done")
EXECUTION_MODES = ("Cloud", "Local", "Split")
LINK = re.compile(r"\[[^\]\n]+\]\(\s*(<[^>\n]+>|[^\s()]+)(?:\s+\"[^\"]*\")?\s*\)")
REFERENCE_DEFINITION = re.compile(r"^ {0,3}\[(?!\^)(?:\\.|[^\[\]\\])+\]:[ \t]*(.*)$")
REFERENCE_TARGET = re.compile(r"""(<[^<>\n]*>|[^\s<>]+)(?:[ \t]+(?:"[^"]*"|'[^']*'|\([^()]*\)))?[ \t]*""")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$")
WORKSPACE_SCRATCH = re.compile(
    r"(?<![\w./-])" + re.escape(str(PurePosixPath('/', 'tmp'))) + r"(?=$|[/\s\"'`;:),])"
)
GITHUB_CREDENTIAL = re.compile(rb"\b(?:gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{82})\b")
PRIVATE_KEY = re.compile(rb"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----")
CREDENTIAL_SIGNATURES = (GITHUB_CREDENTIAL, PRIVATE_KEY)
HARDWARE_ADDRESS = re.compile(rb"(?<![\w:])(?:[0-9a-f]{2}:){5}[0-9a-f]{2}(?![\w:])", re.IGNORECASE)
EXECUTABLE_SUFFIXES = {".py", ".sh", ".yaml", ".yml"}
TEXT_SUFFIXES = EXECUTABLE_SUFFIXES | {".cfg", ".env", ".ini", ".json", ".md", ".toml", ".txt"}
COMMIT_SUBJECT = re.compile(r"[a-z][a-z0-9-]*\([^()\s]+\): \S.*")
RELEASE_TAG = re.compile(r"v(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")
GIT_OBJECT_ID = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")


def git(root, *args, stderr=None):
    return subprocess.check_output(["git", *args], cwd=root, stderr=stderr)


def file_paths(root, *options):
    names = git(root, "ls-files", "-z", *options).split(b"\0")
    return {Path(os.fsdecode(name)) for name in names if name}


def markdown_lines(path):
    return unfenced_markdown_lines(path.read_text(encoding="utf-8").splitlines())


def unfenced_markdown_lines(lines):
    fence = None
    for number, line in enumerate(lines, 1):
        marker = FENCE.match(line)
        if fence is None:
            if marker:
                fence = marker[1]
            else:
                yield number, line
        elif (marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence)
              and not marker[2].strip()):
            fence = None


def headings(lines):
    for number, line in lines:
        match = HEADING.match(line)
        if match:
            yield number, len(match[1]), match[2]


def anchors(lines):
    seen = set()
    for _, _, title in headings(lines):
        title = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", title)
        base = re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")
        slug = base
        duplicate = 0
        while slug in seen:
            duplicate += 1
            slug = f"{base}-{duplicate}"
        seen.add(slug)
    return seen


def link_destinations(lines):
    for index, (number, line) in enumerate(lines):
        for match in LINK.finditer(line):
            yield number, match[1]

        definition = REFERENCE_DEFINITION.match(line)
        if not definition:
            continue
        # Reference links share the target in their definition. Checking that
        # target also covers shortcut links without interpreting bracketed prose.
        target = definition[1]
        if not target and index + 1 < len(lines) and lines[index + 1][0] == number + 1:
            target = lines[index + 1][1].lstrip(" \t")
        match = REFERENCE_TARGET.fullmatch(target)
        if match:
            yield number, match[1]


def link_errors(root, docs):
    doc_anchors = {path: anchors(lines) for path, lines in docs.items()}
    for path, lines in docs.items():
        for number, target_text in link_destinations(lines):
            destination = target_text.strip("<>")
            try:
                url = urlsplit(destination)
            except ValueError:
                yield f"{path}:{number}: invalid Markdown link destination"
                continue
            if url.scheme or url.netloc:
                continue
            target = ((root / path.parent / unquote(url.path)).resolve()
                      if url.path else root / path)
            if not target.is_relative_to(root) or not target.exists():
                yield f"{path}:{number}: missing repository link target {destination}"
            elif url.fragment and target.suffix == ".md":
                relative = target.relative_to(root)
                if unquote(url.fragment) not in doc_anchors.get(relative, ()):
                    yield f"{path}:{number}: missing Markdown anchor {destination}"


def task_metadata(lines):
    fields = {}
    sections = {}
    section = None
    for _, line in lines:
        heading = HEADING.match(line)
        if heading and heading[1] == "##":
            section = heading[2]
            sections.setdefault(section, [])
        elif section is not None:
            if line.strip():
                sections[section].append(line)
        elif line.startswith("|") and line.endswith("|"):
            row = [cell.strip() for cell in line[1:-1].split("|", 1)]
            if len(row) == 2 and row[0] in TASK_FIELDS:
                fields.setdefault(row[0], []).append(row[1].strip("`"))
    return fields, sections


def local_task_links(line):
    for match in LINK.finditer(line):
        destination = match[1].strip("<>").split("#", 1)[0]
        if ":" in destination or destination.startswith("/"):
            continue
        path = Path(posixpath.normpath(f"tasks/{unquote(destination)}"))
        if path.parent == Path("tasks") and path.suffix == ".md" and TASK_ID.fullmatch(path.stem):
            yield path.stem


def task_errors(docs):
    contracts = {path.stem: (path, lines) for path, lines in docs.items()
                 if path.parent == Path("tasks") and path.name.startswith("ENG-")}
    if not contracts:
        return

    backlog = docs.get(Path("tasks/README.md"), ())
    backlog_ids = [task for _, line in backlog if line.startswith("|") for task in local_task_links(line)]
    for task in sorted(set(backlog_ids) - contracts.keys()):
        yield f"tasks/README.md: missing contract for {task}"

    dependencies = {}
    statuses = {}
    for task, (path, lines) in sorted(contracts.items()):
        if not TASK_ID.fullmatch(task):
            yield f"{path}: task filename must use ENG-NNN"
        if backlog_ids.count(task) != 1:
            yield f"{path}: task must appear in the backlog table exactly once"
        title = next((name for _, level, name in headings(lines) if level == 1), "")
        if not title.startswith(f"{task} — "):
            yield f"{path}: heading must start with the task ID followed by an em dash"

        fields, sections = task_metadata(lines)
        for field in TASK_FIELDS:
            values = fields.get(field, ())
            if len(values) != 1 or not values[0]:
                yield f"{path}: expected one nonempty {field} field"
        for section in TASK_SECTIONS:
            if not sections.get(section):
                yield f"{path}: missing or empty {section} section"

        status = fields.get("Status", [""])[0]
        statuses[task] = status
        if status not in TASK_STATUSES:
            yield f"{path}: status must be one of {', '.join(TASK_STATUSES)}"
        if fields.get("Execution", [""])[0] not in EXECUTION_MODES:
            yield f"{path}: execution must be one of {', '.join(EXECUTION_MODES)}"
        if status == "done" and not any(LINK.search(line) for line in sections.get("Closure", ())):
            yield f"{path}: done tasks must link closure evidence"

        reference = fields.get("Dependencies", [""])[0]
        dependencies[task] = set(TASK_ID.findall(reference))
        linked_ids = set(local_task_links(reference))
        for dependency in sorted(dependencies[task]):
            if dependency not in contracts or dependency not in linked_ids:
                yield f"{path}: dependency {dependency} must link a local task contract"

    for task, parents in sorted(dependencies.items()):
        for parent in sorted(parents):
            if statuses[task] == "done" and statuses.get(parent) != "done":
                yield f"{contracts[task][0]}: dependency {parent} is still open"

        remaining = list(parents)
        visited = set()
        while remaining:
            parent = remaining.pop()
            if parent == task:
                yield f"{contracts[task][0]}: task dependency cycle"
                break
            if parent not in visited:
                visited.add(parent)
                remaining.extend(dependencies.get(parent, ()))


def decision_errors(docs):
    used = set()
    for path, lines in sorted(docs.items()):
        if path.parent != Path("docs/decisions") or path.name == "README.md":
            continue
        identifier = re.fullmatch(r"([0-9]{4})-[a-z0-9-]+", path.stem)
        if not identifier or identifier[1] in used:
            yield f"{path}: ADR filename must use a unique NNNN-slug"
            continue
        used.add(identifier[1])
        titles = {title for _, level, title in headings(lines) if level == 2}
        if not {"Context", "Decision"} <= titles or not any("consequences" in title.lower() for title in titles):
            yield f"{path}: ADR requires context, decision, and consequences headings"
        if not any(re.match(r"\*\*Status\*\*:?[ \t]+\S", line) for _, line in lines):
            yield f"{path}: ADR requires a status"


def source_errors(root, paths):
    for path in sorted(paths):
        executable = path.suffix in EXECUTABLE_SUFFIXES
        hardware_record = path.is_relative_to("docs/hardware") or path == Path("docs/PROJECT_CONTEXT.md")
        if path.suffix not in TEXT_SUFFIXES and not path.name.startswith(".env"):
            continue
        source = root / path
        if not source.is_file() or not source.resolve().is_relative_to(root):
            continue
        with source.open("rb") as stream:
            for number, line in enumerate(stream, 1):
                if any(pattern.search(line) for pattern in CREDENTIAL_SIGNATURES):
                    yield f"{path}:{number}: possible checked-in credential"
                if hardware_record and HARDWARE_ADDRESS.search(line):
                    yield f"{path}:{number}: possible private hardware address"
                if executable and WORKSPACE_SCRATCH.search(line.decode("utf-8", errors="replace")):
                    yield f"{path}:{number}: use a workspace scratch path"


def raw_result(root, path):
    source = root / path
    if path.suffix != ".json" or not source.is_file() or not source.resolve().is_relative_to(root):
        return False
    try:
        result = json.loads(source.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return False
    return isinstance(result, dict) and {"run_id", "evidence_kind", "strategies"} <= result.keys()


def repository_errors(root):
    indexed = file_paths(root, "--cached")
    for path in sorted(indexed):
        if path.is_relative_to("results") or raw_result(root, path):
            yield f"{path}: raw run artifacts belong outside Git"

    paths = indexed | file_paths(root, "--others", "--exclude-standard")
    docs = {path: list(markdown_lines(root / path)) for path in sorted(paths)
            if path.suffix == ".md" and (root / path).is_file()
            and (root / path).resolve().is_relative_to(root)}
    yield from link_errors(root, docs)
    yield from task_errors(docs)
    yield from decision_errors(docs)
    yield from source_errors(root, paths)


def github_event_errors(root, event_name, event):
    if event_name == "pull_request":
        request = event["pull_request"]
        before, after = request["base"]["sha"], request["head"]["sha"]
    elif event_name == "push":
        if event["deleted"]:
            return
        if event["ref"].startswith("refs/tags/"):
            tag = event["ref"].removeprefix("refs/tags/")
            if not RELEASE_TAG.fullmatch(tag):
                yield "release tag must use v<release>.<feature>.<fix>"
            elif tag[1:] != __version__:
                yield f"release tag {tag} does not match runner version {__version__}"
            return
        before, after = event["before"], event["after"]
    else:
        return

    if not all(GIT_OBJECT_ID.fullmatch(revision) for revision in (before, after)):
        yield "GitHub event requires valid before and after object IDs"
        return

    history_range = f"{before}..{after}"
    if event_name == "push" and not before.strip("0"):
        default_branch = event["repository"]["default_branch"]
        default_ref = f"refs/remotes/origin/{default_branch}"
        if event["ref"] == f"refs/heads/{default_branch}":
            # The default branch has no previous tip on its first push.
            history_range = after
        else:
            try:
                base = git(root, "rev-parse", "--verify", default_ref).decode().strip()
            except subprocess.CalledProcessError:
                yield f"cannot validate new branch commits: missing {default_ref}"
                return
            history_range = f"{base}..{after}"

    # Check introduced non-merge commits. A force-push still has a previous tip,
    # even if that commit is no longer reachable from the current refs.
    yield from commit_subject_errors(root, history_range)


def commit_subject_errors(root, history_range, *, report_empty=False):
    try:
        history = git(root, "log", "--no-merges", "--format=%H%x00%s", "-z", history_range, "--")
    except subprocess.CalledProcessError:
        yield f"cannot validate commit subjects: Git history is unavailable for {history_range}"
        return
    if not history and report_empty:
        print("No non-merge commits to check in the selected range.")
    records = iter(history.decode("utf-8", errors="replace").split("\0"))
    for revision, subject in zip(records, records):
        if not COMMIT_SUBJECT.fullmatch(subject):
            yield f"commit {revision[:12]}: subject must use type(scope): description"


def local_commit_errors(root, history_range):
    revisions = (history_range if history_range is not None else "@{upstream}..HEAD").split("..")
    if len(revisions) != 2 or not all(revisions) or (history_range and "..." in history_range):
        yield "--commit-range requires two revisions separated by '..' (BASE..TIP)"
        return

    try:
        before, after = (
            git(root, "rev-parse", "--verify", "--end-of-options", f"{revision}^{{commit}}",
                stderr=subprocess.DEVNULL).decode().strip()
            for revision in revisions
        )
    except subprocess.CalledProcessError:
        if history_range is None:
            print("No outgoing range is available. Use --commit-range BASE..TIP to check commit subjects.")
        else:
            yield f"cannot validate commit subjects: Git history is unavailable for {history_range}"
        return

    if git(root, "rev-parse", "--is-shallow-repository").strip() == b"true":
        yield "cannot validate commit subjects in a shallow checkout; fetch full history"
        return

    yield from commit_subject_errors(root, f"{before}..{after}", report_empty=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--commit-range", metavar="BASE..TIP",
        help="check this Git range locally instead of @{upstream}..HEAD",
    )
    args = parser.parse_args()

    errors = list(repository_errors(ROOT))
    if os.environ.get("GITHUB_ACTIONS") == "true":
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
        errors.extend(github_event_errors(ROOT, os.environ["GITHUB_EVENT_NAME"], event))
    else:
        errors.extend(local_commit_errors(ROOT, args.commit_range))
    for error in errors:
        diagnostic = error.encode("utf-8", errors="surrogateescape")
        for signature in (*CREDENTIAL_SIGNATURES, HARDWARE_ADDRESS):
            diagnostic = signature.sub(b"[redacted]", diagnostic)
        print(diagnostic.decode("utf-8", errors="surrogateescape"), file=sys.stderr)
    return bool(errors)


if __name__ == "__main__":
    sys.exit(main())
