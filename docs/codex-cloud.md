# Codex Cloud

Use a private saved environment named `michelinix` with the Codex GitHub connection for `HenriqueMichelini/michelinix`. Use `main` for the standing environment and select a published feature branch when the task needs changes from it. A cloud checkout resolves a GitHub commit. Commit and publish the intended source before expecting it to appear in a fresh task. [Codex Cloud environments](https://learn.chatgpt.com/docs/environments/cloud-environments)

## Tools and network

The harness needs a POSIX shell, Python 3.11 or later, and Git. The repository workflow also uses the GitHub CLI (`gh`), ripgrep (`rg`), and RTK (`rtk`). Python dependencies come from the standard library. Use the environment's existing tools where available and record installs in its setup configuration so a new task starts with the same tools. Use the Cloud package helper where offered for `python3`, `git`, `gh`, `ripgrep`, `curl`, and CA certificates.

Allow `github.com` for HTTPS Git and `api.github.com` for the CLI. Enable package-manager domains during setup if the environment must install packages. The RTK release download also uses `release-assets.githubusercontent.com`. The harness binds only to IPv4 loopback and needs no private network, ingress, or service port. Use real hardware for wired cluster measurements. [Cloud network configuration](https://learn.chatgpt.com/docs/environments/cloud-environments#connect-to-services)

Use [the install script](../scripts/cloud-install.sh) in the Cloud environment's install configuration. Run it from the repository root once it is available in the Cloud checkout. If RTK is missing, the script checks the SHA-256 of the pinned release archive before installing it in `~/.local/bin`. Add that directory to `PATH` for later task shells if it is absent. [RTK v0.38.0 release](https://github.com/rtk-ai/rtk/releases/tag/v0.38.0)

```sh
sh scripts/cloud-install.sh
```

## GitHub access

Use Codex's GitHub connection for checkout and supported repository operations. For GitHub CLI access to the private [project board](https://github.com/users/HenriqueMichelini/projects/2/views/1), first check the credential available to the cloud task. If it lacks Projects access, the owner can supply a dedicated, expiring classic GitHub token as the `GH_TOKEN` **network secret**, allowed only for HTTPS requests to `api.github.com`. `read:project` is sufficient for queries, and `project` enables updates to Projects the owner can access. Keep repository writes on the Codex connection where supported and grant additional token rights only for operations that require them. [GitHub Projects authentication](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/using-the-api-to-manage-projects#authentication)

Enter the value directly in Codex's personal vault or environment secret settings. The proxy supplies it to the permitted service and the CLI reads the placeholder as `GH_TOKEN`. For routine development tasks, choose **Approve for me** when available in the Cloud task controls. Configured access supports noninteractive commands. Changes to service permissions or new access still require the owner's approval. [Codex Cloud network secrets](https://learn.chatgpt.com/docs/environments/cloud-environments#configure-environment-variables-and-network-secrets) · [GitHub CLI environment variables](https://cli.github.com/manual/gh_help_environment)

## Verify a fresh task

Run the preflight after publishing the environment, using a new task started from the published version.

```sh
rtk proxy sh scripts/cloud-preflight.sh --cloud
```

Record the checked-out commit, the test results including loopback, the authenticated repository read, and the project update permission reported by GitHub. The preflight makes only read queries, so a passing run establishes reported access and leaves actual writes to the authorized task that needs them. For a local tool and test check without GitHub access, omit `--cloud`. The local harness test retains its normal permission skip on a socket-restricted host.
