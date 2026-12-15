# GitHub workflow

Use the [GitHub repository](https://github.com/HenriqueMichelini/michelinix) for code and project documentation. Use GitHub Issues for work contracts, the [michelinix project board](https://github.com/users/HenriqueMichelini/projects/2/views/1) for progress, repository milestones for outcomes, pull requests for review, Actions for CI, and GitHub Releases for tagged project releases.

## Task board

Before choosing work from the backlog or recommending what to do next, read the live Michelinix board. Match cards to their `ENG-NNN` contracts. Use current board status together with contract priority, dependencies, and authorized scope to pick the highest-priority task that can proceed. If access fails, report the specific obstacle. Any next-task suggestion based on local records alone is provisional.

| Status | Meaning |
| --- | --- |
| `TODO` | Work is queued with scope, dependencies, acceptance criteria, and expected evidence. |
| `DOING` | Work is in progress. Record the next step in the task record if work is interrupted. |
| `BLOCKED` | A specific prerequisite prevents progress. Record that prerequisite in the task record. |
| `DONE` | Acceptance criteria have been checked and closure evidence is linked. Close the linked issue if authorized. |

The board owns progress status. The task record holds the scope, acceptance criteria, and closure evidence. Each [milestone](milestones.md) owns its exit criteria. Link pull requests and redacted experiment evidence from the relevant task records. The [foundation decision](decisions/0001-local-harness.md) records where evidence lives.

### Updating cards

Task selection and recommendations are read-only. Update existing cards when the user asks for a board update or has already authorized board updates for the work in scope. Keep edits to the authorized cards and fields. Use verified results and specific blockers, link shareable evidence, and read the affected cards back to confirm the update.

### GitHub CLI fallback

If the GitHub connector lacks Projects operations, use the authenticated GitHub CLI. Project `2` belongs to the user `HenriqueMichelini`. With CLI scope-based authentication, `read:project` is sufficient for reads. Writes need `project` scope and an identity with edit access. Use existing authorized credentials. [GitHub Projects API and authentication](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/using-the-api-to-manage-projects)

```sh
rtk proxy gh project item-list 2 --owner HenriqueMichelini --limit 100 --format json
```

Check `totalCount` and increase the limit if the list is incomplete. If the CLI reports `unknown owner type`, query the user-owned project directly.

```sh
rtk proxy gh api graphql --paginate -f query='
  query($endCursor: String) {
    user(login: "HenriqueMichelini") {
      projectV2(number: 2) {
        id
        items(first: 50, after: $endCursor) {
          nodes {
            id
            content {
              ... on DraftIssue { id title body }
              ... on Issue { title url }
            }
            fieldValueByName(name: "Status") {
              ... on ProjectV2ItemFieldSingleSelectValue { name }
            }
          }
          pageInfo { hasNextPage endCursor }
        }
      }
    }
  }'
```

For an authorized status change, get the current Status field and option IDs with `rtk proxy gh project field-list 2 --owner HenriqueMichelini --format json`. Use `gh project item-edit` with `--id` (project item ID), `--project-id`, `--field-id`, and `--single-select-option-id`. If the owner lookup fails, use `gh api graphql` and query the same project's `field(name: "Status")` for its single-select field and option IDs. The GraphQL mutations are `updateProjectV2ItemFieldValue` for status and `updateProjectV2DraftIssue` for draft text. The draft mutation takes the draft content ID. [GitHub CLI item-edit reference](https://cli.github.com/manual/gh_project_item-edit)

## Initial migration

For tasks tracked by draft cards, the [local task contract](../tasks/README.md) remains the task record during migration. When moving a draft to a repository Issue, retain the task ID, carry over the acceptance criteria and evidence, and link the corresponding milestone. Verify the card, issue link, and milestone before treating the issue as the task record.
