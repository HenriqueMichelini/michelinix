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

### Check Project registration

When drafting new `ENG-NNN` contracts, establish whether the work includes Project registration. Before handing off a new task, publishing its contract, or reporting a task complete, look up each affected ID on the live Project. Check that each ID has one active card with the current status. For completed work, check that the card links to the contract and verified evidence.

Add or update cards within the authorized Project scope, then read them back. Reuse a matching card or an existing issue that covers the work. A Project draft can hold a new contract when authorization covers Project registration. Repository issue operations have their own [authorization and duplicate checks](#repository-issues).

Include the verified card link in the handoff for each new or completed task. If registration or verification is pending, identify the task ID and the specific reason. Local drafts and authorized Git pushes can proceed while Project access or authorization is pending.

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

## Repository issues

Reading and suggesting changes are read-only. Create, edit, comment on, assign, label, link, or close issues only when the user requests the operation or has already authorized that kind of issue work within scope. Implementation permission alone does not authorize tracker writes. Issue edits and changes to Project membership or status each need authorization. A request covering both permits both.

| Operation | Rule |
| --- | --- |
| Create | Confirm the request is distinct and has a defined outcome. Use the [engineering issue form](../.github/ISSUE_TEMPLATE/engineering.yml) or its five headings. Preserve an existing `ENG-NNN` ID in the title when the issue is the task contract. A separate prerequisite should link to the parent task. |
| Update | Fetch the latest issue first. Preserve the existing contract, owner assignments, labels, and milestone unless the requested change affects them. Record verified results, the exact blocker if there is one, and the next runnable step. Link redacted evidence and keep private results out of the tracker. |
| Close | For completed work, check acceptance criteria, link closure evidence, and use the completed reason. Use automatic closing keywords in a PR only when closure is authorized and the PR satisfies the issue's acceptance criteria. For an authorized duplicate or cancellation, link the surviving issue or record the decision and use the matching close reason. A blocked issue stays open. |

### Duplicate checks and board links

1. Search the repository's open and closed issues for the exact task ID, then for distinctive title or scope terms. Read plausible matches, including the reason any matching issue was closed. Check the live board for a matching draft or linked issue. If a required lookup fails, report the access problem before creating a new issue.
2. Reuse the existing issue when it covers the same work. If a draft card is the work contract being migrated, prepare and validate its body, then use GitHub's **Convert to issue** action on that card. Preserve the task ID, scope, evidence, and milestone. A prerequisite tracked in a separate issue can link to the existing card without replacing it. [Convert a draft issue](https://docs.github.com/en/issues/planning-and-tracking-with-projects/managing-items-in-your-project/converting-draft-issues-to-issues)
3. For newly authorized work that belongs on the board, add its repository issue to Project `2` only if it is absent. Set the appropriate status if authorized and link the issue to its task record or milestone as applicable. Read back the issue and board entry to verify the changes. If creation succeeded and linking failed, retry the link using the existing issue URL.

### Issue tools and validation

Prefer the GitHub connector for issue operations it supports. Use authenticated `gh` if the connector lacks the operation or access and the CLI has the authorized access. Set the repository explicitly. For duplicate checks, run the search once with the task ID and again with relevant scope terms.

```sh
rtk proxy gh issue list --repo HenriqueMichelini/michelinix --state all --search 'ENG-NNN' --limit 100
rtk proxy gh issue view "$issue_url" --repo HenriqueMichelini/michelinix
```

For CLI or connector creation and body edits, prepare the Markdown body in the workspace and validate it before sending. Use `gh issue create --body-file`, `gh issue edit --body-file`, `gh issue comment`, or `gh issue close --reason` as applicable. For an authorized board link, use `rtk proxy gh project item-add 2 --owner HenriqueMichelini --url "$issue_url"`. If the CLI's owner lookup fails, use the project node ID from the [Projects fallback](#github-cli-fallback), get the issue node ID with `gh issue view --json id`, and use the `addProjectV2ItemById` GraphQL mutation. Verify the result before retrying any write that may already have succeeded. [GitHub CLI issue reference](https://cli.github.com/manual/gh_issue) · [GitHub CLI project item-add](https://cli.github.com/manual/gh_project_item-add)

```sh
rtk proxy python3 -B -m scripts.issue_contract --body-file "$issue_body"
```

The form requires **Objective**, **Scope**, **Dependencies**, **Acceptance criteria**, and **Validation and evidence**. Use `None` for dependencies only when there are none. Use level-two or level-three Markdown headings for those sections. GitHub's chooser reserves blank issues for maintainers. The [Issue contract workflow](../.github/workflows/issue-contract.yml) flags missing or empty sections on issue open, reopen, or body edit. It reports format failures in Actions after submission. Duplicate detection, write authorization, evidence quality, and board membership are checked by the agent before it acts. [GitHub issue form schema](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-githubs-form-schema) · [Template chooser settings](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/configuring-issue-templates-for-your-repository)

## Initial migration

For tasks tracked by draft cards, the [local task contract](../tasks/README.md) remains the task record during migration. When moving a draft to a repository Issue, retain the task ID, carry over the acceptance criteria and evidence, and link the corresponding milestone. Verify the card, issue link, and milestone before treating the issue as the task record.
