# Helm

Plan project work in Codex, report status from evidence, and pick up a project from its latest checkpoint.

> **New in 0.1.2**. The updater checks that the marketplace is on the GitHub repository’s main branch before refreshing it.

## Install

Use a Codex client with support for Git-backed marketplaces. The commands below use the Codex CLI. Use one Helm edition per Codex profile so `$helm` selects a single skill. While the repository is private, Git must already have access to it.

```sh
codex plugin marketplace add jdlnolen/helm-orchestrator --ref main
codex plugin add helm@jdlnolen-helm-public
```

Start a new Codex session. Type `$` and select **Helm** from the skill picker, then add `help` after the selected mention and send. This guide writes the resulting command as `$helm help`. Codex may show the qualified skill name `helm:helm`. Select the picker entry for each Helm command so Codex attaches the skill.

Help, project status, and the demo work from local files. Package status and updates also use Python 3 and an authenticated GitHub CLI (`gh`).

## Commands

| Prompt | What you get |
| --- | --- |
| `$helm help` | Commands and a starting prompt |
| `$helm status` | A read-only summary of the current project using available evidence |
| `$helm status package` | The installed and upstream package versions and verification result |
| `$helm demo` | A walkthrough of the synthetic Trail Notes dashboard |
| `$helm plan` | An outcome, steps, and verification checks for a task |
| `$helm work` | Execution and verification of a task you authorize |
| `$helm update` | Refresh this Helm installation from its GitHub marketplace |

For a real project, open its folder in Codex and send `$helm status`. Mention a checkpoint or dashboard if the project uses one. When you're ready to proceed, name the task and its acceptance check in a `$helm work` prompt.

## Walk through a sample project

Select Helm and send `$helm demo`, or open [the dashboard HTML](examples/dashboard.html) from a local checkout. The fictional Trail Notes dashboard shows the verified three-note example, a pending empty-selection check, and a prompt you can copy. Use [the sample checkpoint](examples/trail-notes.md) to see what evidence supports the status summary.

## Updates

Send `$helm update` to refresh the registered GitHub marketplace and update the installed package. Helm checks the GitHub marketplace source and branch before refresh and compares the installed files with a GitHub inventory pinned to a commit. Start a new session after an update, then send `$helm status package` to review the installed version and verification result.

See the [optional integration guides](INTEGRATION.md) for using Helm with tools you already have. See [LICENSE](LICENSE) for the MIT license.
