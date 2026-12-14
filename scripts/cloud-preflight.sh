#!/bin/sh
set -eu

fail() {
    printf 'Cloud preflight: %s\n' "$1" >&2
    exit 1
}

mode=${1-}
if [ "$#" -gt 1 ] || { [ -n "$mode" ] && [ "$mode" != --cloud ]; }; then
    fail 'usage: sh scripts/cloud-preflight.sh [--cloud]'
fi

for tool in rtk python3 git gh rg; do
    command -v "$tool" >/dev/null 2>&1 || fail "missing required tool: $tool"
done

cd "$(rtk proxy dirname "$0")/.."
rtk proxy python3 -B -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else "Python 3.11 or later is required")'
revision=$(rtk proxy git rev-parse --verify HEAD)
worktree=$(rtk proxy git --no-optional-locks status --porcelain --untracked-files=normal)
printf 'Revision: %s\n' "$revision"
if [ -n "$worktree" ]; then
    printf '%s\n' 'Worktree: dirty'
else
    printf '%s\n' 'Worktree: clean'
fi
printf '%s\n' 'Required development tools are available.'

if [ "$mode" != --cloud ]; then
    rtk proxy sh scripts/verify.sh
    exit 0
fi

CI=true rtk proxy sh scripts/verify.sh

# Keep credential-bearing client diagnostics out of preflight output.
export GH_PROMPT_DISABLED=1 GH_NO_UPDATE_NOTIFIER=1
unset GH_DEBUG DEBUG
rtk proxy gh api --hostname github.com user --silent >/dev/null 2>&1 ||
    fail 'GitHub API login failed. Check the cloud GitHub credential and api.github.com access.'
rtk proxy gh api --hostname github.com repos/HenriqueMichelini/michelinix --silent >/dev/null 2>&1 ||
    fail 'The GitHub API could not read HenriqueMichelini/michelinix.'

viewer_can_update=$(
    if [ -n "${MICHELINIX_PROJECT_TOKEN:-}" ]; then
        export GH_TOKEN="$MICHELINIX_PROJECT_TOKEN"
    fi
    rtk proxy gh api graphql --hostname github.com \
        -f 'query=query { user(login: "HenriqueMichelini") { projectV2(number: 2) { viewerCanUpdate } } }' \
        --jq '.data.user.projectV2.viewerCanUpdate' 2>/dev/null
) ||
    fail 'GitHub Projects access failed. Check the GitHub credential scope and project access.'
[ "$viewer_can_update" = true ] || fail 'GitHub did not report update access on project #2.'

printf '%s\n' 'GitHub API read checks passed. GitHub reports project #2 update access.'
