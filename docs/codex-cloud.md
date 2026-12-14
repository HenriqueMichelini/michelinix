# Codex Cloud

Use the verified Default Cloud fallback below while the private saved `michelinix` environment is unavailable. [Codex Cloud environments](https://learn.chatgpt.com/docs/environments/cloud-environments)

## Environment setup

Allow `github.com` for checkout, `api.github.com` for GitHub CLI access, and `release-assets.githubusercontent.com` for the installer. Enable any required package-mirror domains for setup only. Add `~/.local/bin` to later task shells if it is absent. [Cloud network configuration](https://learn.chatgpt.com/docs/environments/cloud-environments#connect-to-services)

When the environment already has a repository checkout, run its install command from the repository root.

```sh
sh scripts/cloud-install.sh
```

## Saved environment publication

Managed checkout returned `github_resolved_commit_invalid` for the SHA-256 repository. Revision 5 of the private draft used zero managed repositories, a pinned standard HTTPS Git bootstrap, and restricted networking. [Cloud onboarding record](https://chatgpt.com/local/6b1f31f9-0814-83ea-a731-ca79e2c12006)

On 2026-12-14, both attempts to publish revision 5 failed after the settings were saved.

- **Initial publish.** After applying the draft and selecting **Save for future chats**, Codex still showed **Publishing…** at about 10 minutes and later returned **Couldn’t publish environment**.
- **Retry.** The same settings were retried once. Codex still showed **Publishing…** at 29:22 and subsequently returned **Couldn’t publish environment** again.

The Codex bug report was submitted under feedback ID `e60841e5-9ea4-479f-b445-59b711c6a225`. A fresh task from the saved environment remains unverified. [Cloud setup chat](https://chatgpt.com/local/6b1f31f9-0814-83ea-a731-ca79e2c12006)

## Verified Default Cloud fallback

In a fresh **Default Cloud** workspace, use the pinned branch and commit below. Standard HTTPS Git checked out that exact revision in the smoke test. The test ran with checksum-verified RTK 0.38.0 and ripgrep 15.2.0. All five verifier tests passed, including both live IPv4 loopback strategies, with zero skips. The smoke test explicitly added `~/.local/bin` to `PATH`. [Default Cloud smoke test](https://chatgpt.com/local/6b1f31aa-8518-83e8-846c-5374781f502b)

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
