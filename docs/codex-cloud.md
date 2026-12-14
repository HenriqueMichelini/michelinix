# Codex Cloud

The planned shared setup is a private saved environment named `michelinix`, using the Codex GitHub connection and `main` as its default branch. Select the published branch required by the task. [Codex Cloud environments](https://learn.chatgpt.com/docs/environments/cloud-environments)

## Environment setup

Allow `github.com` for checkout, `api.github.com` for GitHub CLI access, and `release-assets.githubusercontent.com` for the installer. Enable any required package-mirror domains for setup only. Add `~/.local/bin` to later task shells if it is absent. [Cloud network configuration](https://learn.chatgpt.com/docs/environments/cloud-environments#connect-to-services)

Set the saved environment's install command to run from the repository root.

```sh
sh scripts/cloud-install.sh
```

## Standard Git checkout if managed provisioning fails

Codex's managed checkout returned `github_resolved_commit_invalid` for the SHA-256 repository. Standard HTTPS Git cloned the pinned branch below in a working Default Cloud task. All five harness tests passed there, including both loopback strategies. [Cloud smoke test](https://chatgpt.com/local/6b1f31aa-8518-83e8-846c-5374781f502b)

From a fresh Cloud workspace, use the verified branch and initial commit. Revision 5 of the reusable draft saved a bootstrap for this commit with zero managed repositories and restricted networking. Publishing the environment and verifying a fresh task remain pending. [Cloud onboarding record](https://chatgpt.com/local/6b1f31f9-0814-83ea-a731-ca79e2c12006)

```sh
set -eu
git clone --single-branch --branch codex/cloud-harness \
  https://github.com/HenriqueMichelini/michelinix.git michelinix
cd michelinix
test "$(git rev-parse HEAD)" = 0b1c360c88510171bbfcc4cc42dffb81cf7511357a9ddaea487ec2df58514ad5
sh scripts/cloud-install.sh
export PATH="$HOME/.local/bin:$PATH"
CI=true rtk proxy sh scripts/verify.sh
```

## GitHub access

The Default Cloud smoke test authenticated to GitHub, and the API reported the private [project board](https://github.com/users/HenriqueMichelini/projects/2/views/1) as inaccessible to that credential. The owner can supply a dedicated, expiring classic token as the `MICHELINIX_PROJECT_TOKEN` network secret allowed only for HTTPS to `api.github.com`. Use `read:project` for separate read-only queries. The update-readiness check requires `project` scope and a GitHub identity with board update permission. Access using the Cloud Projects secret remains unverified. [GitHub Projects authentication](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/using-the-api-to-manage-projects#authentication)

Enter the value directly in the vault or environment secret settings. Changes to service permissions or new access require the owner's approval. [Codex Cloud network secrets](https://learn.chatgpt.com/docs/environments/cloud-environments#configure-environment-variables-and-network-secrets)

## Verify a fresh task

Run the preflight after publishing the environment, using a new task started from the published version.

```sh
rtk proxy sh scripts/cloud-preflight.sh --cloud
```

Save the preflight output. It establishes reported permissions on the queried identity. Actual writes belong to the task that needs them.
