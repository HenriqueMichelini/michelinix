from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from subprocess import CalledProcessError
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import call, patch

from benchmark_harness import __version__
from scripts.repo_lint import (
    TASK_SECTIONS,
    git,
    github_event_errors,
    link_errors,
    local_commit_errors,
    markdown_lines,
    repository_errors,
    source_errors,
    task_errors,
)


RESULTS = Path(__file__).resolve().parents[1] / "results"


def numbered(content):
    return list(enumerate(content.splitlines(), 1))


def task(task_id, status, dependency, closure):
    sections = {section: "Description" for section in TASK_SECTIONS}
    sections["Closure"] = closure
    body = "\n".join(f"## {section}\n{text}" for section, text in sections.items())
    return numbered(f"""# {task_id} — Title

| Phase | E0 |
| Status | `{status}` |
| Execution | `Local` |
| Dependencies | {dependency} |

{body}
""")


class RepositoryLintTests(unittest.TestCase):
    def setUp(self):
        RESULTS.mkdir(exist_ok=True)
        directory = TemporaryDirectory(prefix="repo-lint-", dir=RESULTS)
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def write(self, path, contents):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(contents, encoding="utf-8")
        return Path(path)

    def commit(self, subject):
        git(self.root, "-c", "user.name=Repository lint test", "-c", "user.email=lint@example.invalid",
            "-c", "commit.gpgSign=false", "commit", "-q", "--allow-empty", "-m", subject)
        return git(self.root, "rev-parse", "HEAD").decode().strip()

    def test_links_resolve_encoded_names_and_duplicate_headings_outside_code_fences(self):
        source = self.write("README.md", """
[valid](<a%20b.md#51-try-it-1>)
[bad heading](a%20b.md#missing)
~~~md
[example](missing.md)
~~~
[missing file](missing.md)
""")
        target = self.write("a b.md", "## 5.1 Try it\n## 5.1 Try it\n")
        docs = {path: list(markdown_lines(self.root / path)) for path in (source, target)}
        self.assertEqual(list(link_errors(self.root, docs)), [
            "README.md:3: missing Markdown anchor a%20b.md#missing",
            "README.md:7: missing repository link target missing.md",
        ])

    def test_reference_links_check_targets_at_the_definition(self):
        source = self.write("README.md", """[full label][full] [collapsed][] [shortcut] [ordinary prose]

[full]: missing-full.md "Description"
[collapsed]: <missing collapsed.md>
[shortcut]:
  a%20b.md#missing
[good]: <a b.md#present> 'Description'
[external]: https://example.invalid/no-local-check
[^footnote]: unlinked-prose

~~~md
[example]: missing-example.md
~~~
""")
        target = self.write("a b.md", "## Present\n")
        docs = {path: list(markdown_lines(self.root / path)) for path in (source, target)}
        self.assertEqual(list(link_errors(self.root, docs)), [
            "README.md:3: missing repository link target missing-full.md",
            "README.md:4: missing repository link target missing collapsed.md",
            "README.md:5: missing Markdown anchor a%20b.md#missing",
        ])

    def test_done_task_requires_done_dependency_and_linked_evidence(self):
        docs = {
            Path("tasks/README.md"): numbered(
                "| 1 | [ENG-000](ENG-000.md) |\n| 2 | [ENG-001](ENG-001.md) |"
            ),
            Path("tasks/ENG-000.md"): task("ENG-000", "blocked", "None", "Missing equipment"),
            Path("tasks/ENG-001.md"): task("ENG-001", "done", "[ENG-000](ENG-000.md)", "Claim"),
        }
        self.assertEqual(list(task_errors(docs)), [
            "tasks/ENG-001.md: done tasks must link closure evidence",
            "tasks/ENG-001.md: dependency ENG-000 is still open",
        ])

    def test_dependency_cycle_and_duplicate_backlog_entry_fail(self):
        docs = {
            Path("tasks/README.md"): numbered(
                "| 1 | [ENG-000](ENG-000.md) |\n| 2 | [ENG-000](ENG-000.md) |"
            ),
            Path("tasks/ENG-000.md"): task(
                "ENG-000", "planned", "[ENG-000](ENG-000.md)", "Pending"
            ),
        }
        self.assertEqual(list(task_errors(docs)), [
            "tasks/ENG-000.md: task must appear in the backlog table exactly once",
            "tasks/ENG-000.md: task dependency cycle",
        ])

    def test_dependency_cannot_point_to_external_file_with_same_name(self):
        docs = {
            Path("tasks/README.md"): numbered(
                "| 1 | [ENG-000](ENG-000.md) |\n| 2 | [ENG-001](ENG-001.md) |"
            ),
            Path("tasks/ENG-000.md"): task("ENG-000", "blocked", "None", "Missing equipment"),
            Path("tasks/ENG-001.md"): task(
                "ENG-001", "planned", "[ENG-000](https://example.invalid/ENG-000.md)", "Pending"
            ),
        }
        self.assertEqual(list(task_errors(docs)), [
            "tasks/ENG-001.md: dependency ENG-000 must link a local task contract",
        ])

    def test_raw_artifact_guard_checks_index_even_for_ignored_files(self):
        git(self.root, "-c", "init.defaultBranch=main", "init", "-q")
        self.write(".gitignore", "/results/\n")
        self.write("results/raw.json", "{}")
        self.assertEqual(list(repository_errors(self.root)), [])
        git(self.root, "add", "--force", "results/raw.json")
        self.assertEqual(list(repository_errors(self.root)), [
            "results/raw.json: raw run artifacts belong outside Git",
        ])

    def test_raw_result_shape_is_detected_outside_the_results_directory(self):
        git(self.root, "-c", "init.defaultBranch=main", "init", "-q")
        self.write("config/example.json", '{"evidence_kind": "loopback"}')
        self.write("docs/renamed.json", '{"run_id": "fixture", "evidence_kind": "loopback", "strategies": {}}')
        git(self.root, "add", "config/example.json", "docs/renamed.json")
        self.assertEqual(list(repository_errors(self.root)), [
            "docs/renamed.json: raw run artifacts belong outside Git",
        ])

    def test_sensitive_literals_are_flagged_without_printing_values(self):
        fixture_credential = "ghp_" + "a" * 36
        fixture_address = ":".join(["02", "00", "00", "00", "00", "01"])
        forbidden_scratch = "/" + "tmp/run.json"
        paths = {
            self.write("docs/hardware/inventory.md", fixture_address + "\n"),
            self.write("scripts/run.sh", f"echo '{fixture_credential}'\necho '{forbidden_scratch}'\n"),
            self.write("README.md", "Filesystem policy mentions " + forbidden_scratch + "\n"),
        }
        self.assertEqual(list(source_errors(self.root, paths)), [
            "docs/hardware/inventory.md:1: possible private hardware address",
            "scripts/run.sh:1: possible checked-in credential",
            "scripts/run.sh:2: use a workspace scratch path",
        ])

    def test_local_default_checks_only_commits_beyond_the_upstream(self):
        git(self.root, "init", "-q", "-b", "main")
        self.commit("docs: already published")
        git(self.root, "checkout", "-qb", "feature")
        git(self.root, "branch", "--set-upstream-to=main")
        invalid = self.commit("docs: outgoing")
        self.commit("docs(workflow): describe verification")

        self.assertEqual(list(local_commit_errors(self.root, None)), [
            f"commit {invalid[:12]}: subject must use type(scope): description",
        ])

    def test_local_empty_upstream_range_reports_that_no_commits_were_checked(self):
        git(self.root, "init", "-q", "-b", "main")
        self.commit("docs: already published")
        git(self.root, "checkout", "-qb", "feature")
        git(self.root, "branch", "--set-upstream-to=main")

        with redirect_stdout(StringIO()) as output:
            self.assertEqual(list(local_commit_errors(self.root, None)), [])
        self.assertIn("No non-merge commits to check", output.getvalue())

    def test_local_detached_head_can_check_published_commits_with_an_explicit_range(self):
        git(self.root, "init", "-q", "-b", "main")
        base = self.commit("chore(root): initialize repository")
        invalid = self.commit("docs: already published")
        git(self.root, "checkout", "-q", "--detach")

        with redirect_stdout(StringIO()) as output:
            self.assertEqual(list(local_commit_errors(self.root, None)), [])
        self.assertIn("No outgoing range is available", output.getvalue())
        self.assertEqual(list(local_commit_errors(self.root, f"{base}..HEAD")), [
            f"commit {invalid[:12]}: subject must use type(scope): description",
        ])

    def test_local_explicit_range_rejects_missing_endpoints_and_other_revision_queries(self):
        for history_range in ("HEAD", "HEAD..", "..HEAD", "main...HEAD"):
            with self.subTest(history_range=history_range), patch("scripts.repo_lint.git") as git_call:
                self.assertEqual(list(local_commit_errors(self.root, history_range)), [
                    "--commit-range requires two revisions separated by '..' (BASE..TIP)",
                ])
                git_call.assert_not_called()

    def test_local_explicit_range_fails_if_history_is_unavailable(self):
        git(self.root, "init", "-q", "-b", "main")
        self.commit("chore(root): initialize repository")
        for history_range in ("missing..HEAD", "--grep=main..HEAD"):
            with self.subTest(history_range=history_range):
                self.assertEqual(list(local_commit_errors(self.root, history_range)), [
                    f"cannot validate commit subjects: Git history is unavailable for {history_range}",
                ])

    def test_local_explicit_range_fails_for_shallow_history(self):
        before, after = b"1" * 64 + b"\n", b"2" * 64 + b"\n"
        with patch("scripts.repo_lint.git", side_effect=[before, after, b"true\n"]) as git_call:
            self.assertEqual(list(local_commit_errors(self.root, "main..HEAD")), [
                "cannot validate commit subjects in a shallow checkout; fetch full history",
            ])
        self.assertEqual(git_call.call_args, call(self.root, "rev-parse", "--is-shallow-repository"))

    def test_pull_request_checks_only_the_supplied_range(self):
        base = "1" * 64
        head = "2" * 64
        valid = b"3" * 64 + b"\0feat(tcp): reuse connections\0"
        invalid = b"4" * 64 + b"\0Unstructured subject\0"
        request = {"pull_request": {"base": {"sha": base}, "head": {"sha": head}}}
        with patch("scripts.repo_lint.git", return_value=valid + invalid) as git_log:
            self.assertEqual(list(github_event_errors(self.root, "pull_request", request)), [
                "commit 444444444444: subject must use type(scope): description",
            ])
        git_log.assert_called_once_with(
            self.root, "log", "--no-merges", "--format=%H%x00%s", "-z", f"{base}..{head}", "--"
        )

    def test_force_push_uses_the_event_boundary_for_the_default_branch(self):
        before, after = "1" * 64, "2" * 64
        event = {"deleted": False, "forced": True, "ref": "refs/heads/main",
                 "before": before, "after": after, "repository": {"default_branch": "main"}}
        invalid = after.encode() + b"\0Unstructured subject\0"
        with patch("scripts.repo_lint.git", return_value=invalid) as git_log:
            self.assertEqual(list(github_event_errors(self.root, "push", event)), [
                "commit 222222222222: subject must use type(scope): description",
            ])
        git_log.assert_called_once_with(
            self.root, "log", "--no-merges", "--format=%H%x00%s", "-z", f"{before}..{after}", "--"
        )

    def test_push_fails_when_the_event_range_is_unavailable(self):
        before, after = "1" * 64, "2" * 64
        event = {"deleted": False, "forced": True, "ref": "refs/heads/main",
                 "before": before, "after": after, "repository": {"default_branch": "main"}}
        with patch("scripts.repo_lint.git", side_effect=CalledProcessError(128, "git log")):
            self.assertEqual(list(github_event_errors(self.root, "push", event)), [
                f"cannot validate commit subjects: Git history is unavailable for {before}..{after}",
            ])

    def test_new_branch_uses_the_default_branch_boundary(self):
        base, after = "1" * 64, "2" * 64
        event = {"deleted": False, "ref": "refs/heads/feature", "before": "0" * 64,
                 "after": after, "repository": {"default_branch": "main"}}
        with patch("scripts.repo_lint.git", side_effect=[f"{base}\n".encode(), b""]) as git_call:
            self.assertEqual(list(github_event_errors(self.root, "push", event)), [])
        self.assertEqual(git_call.call_args_list, [
            call(self.root, "rev-parse", "--verify", "refs/remotes/origin/main"),
            call(self.root, "log", "--no-merges", "--format=%H%x00%s", "-z", f"{base}..{after}", "--"),
        ])

    def test_new_branch_without_a_default_branch_boundary_fails(self):
        event = {"deleted": False, "ref": "refs/heads/feature", "before": "0" * 64,
                 "after": "2" * 64, "repository": {"default_branch": "main"}}
        with patch("scripts.repo_lint.git", side_effect=CalledProcessError(128, "git rev-parse")):
            self.assertEqual(list(github_event_errors(self.root, "push", event)), [
                "cannot validate new branch commits: missing refs/remotes/origin/main",
            ])

    def test_first_push_to_the_default_branch_checks_all_its_ancestry(self):
        after = "2" * 64
        event = {"deleted": False, "ref": "refs/heads/main", "before": "0" * 64,
                 "after": after, "repository": {"default_branch": "main"}}
        with patch("scripts.repo_lint.git", return_value=b"") as git_log:
            self.assertEqual(list(github_event_errors(self.root, "push", event)), [])
        git_log.assert_called_once_with(
            self.root, "log", "--no-merges", "--format=%H%x00%s", "-z", after, "--"
        )

    def test_release_tag_requires_version_shape_and_matches_runner_version(self):
        def check(tag):
            return list(github_event_errors(
                self.root, "push", {"deleted": False, "ref": f"refs/tags/{tag}"}
            ))

        self.assertEqual(check(f"v{__version__}"), [])
        self.assertEqual(check("v01.0.0"), ["release tag must use v<release>.<feature>.<fix>"])
        self.assertEqual(check("v1234.0.0"), [
            f"release tag v1234.0.0 does not match runner version {__version__}",
        ])
