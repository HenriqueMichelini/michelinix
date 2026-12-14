# Versioning

## Commit messages

Use `<type>(<scope>): <description>`. Choose a type that describes the change, such as `feat`, `fix`, `perf`, `docs`, `refactor`, `test`, `build`, `ci`, or `chore`. Name the affected area in the scope and describe the change in a short phrase led by a verb.

```text
feat(transport): add connection reuse
fix(benchmark): retain partial results
docs(versioning): document release tags
```

## Release tags

Use one version for the repository. Tag a release with `v<release>.<feature>.<fix>` and choose the highest field that applies to the changes since the previous tag. Reset every field to the right of the incremented field to zero.

| Field | When to increment | Example from `v0.2.1` |
| --- | --- | --- |
| Release (first) | Start a new project release series. | `v1.0.0` |
| Feature (second) | Add or remove a capability. | `v0.3.0` |
| Fix (third) | Correct existing behavior. | `v0.2.2` |

When preparing a release, set the benchmark runner's reported version to the numeric part of the repository tag. Schema versions track benchmark configuration and result format compatibility. A benchmark run records its source commit, worktree state, and configuration so runs between tags can be traced as well.
