# Versioning

## Commit messages

Use `type(scope): description` with a short, verb-led description of the change. The repository linter checks the subject shape. Review checks whether the type, scope, and wording describe the change.

Before pushing to the branch you track, run `sh scripts/verify.sh`. It checks the subjects of non-merge commits in `@{upstream}..HEAD` using the upstream ref in your checkout. Fetch if that ref may be out of date. If the range has no non-merge commits or the upstream is unavailable, the verifier reports that no subjects were checked.

Before pushing a new `ENG-NNN` task contract, follow the [Project registration check](github-workflow.md#check-project-registration).

For a first push without an upstream, a different push target, or a review of already published commits, pass the intended range. For example, use `sh scripts/verify.sh --commit-range origin/main..HEAD` before opening a pull request into `main`. Commit subject checks require full Git history. GitHub Actions uses the push or pull request event to choose its range.

## Release tags

Use one repository version in the form `v<release>.<feature>.<fix>`. Match the numeric part to the benchmark runner version.

Choose the highest release field that applies to the changes since the previous tag. Reset every field to its right to zero.

| Field | When to increment | Example from `v0.2.1` |
| --- | --- | --- |
| Release (first) | Start a new project release series. | `v1.0.0` |
| Feature (second) | Add or remove a capability. | `v0.3.0` |
| Fix (third) | Correct existing behavior. | `v0.2.2` |

Schema versions track configuration and result compatibility. [Repository checks](../scripts/repo_lint.py) own the commit and tag syntax checks.
