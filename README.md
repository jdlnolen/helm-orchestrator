# Helm

Helm is a project orchestration plugin for Codex. Open a project folder, tell Helm what you want to accomplish, and use it to plan the work, review the evidence, or resume from a checkpoint.

> **New in 0.1.4**. See the suggested model assignments for planning, review, implementation, and dashboard schematics.

[Get started](#get-started) · [Commands](#commands) · [Sample dashboard](#sample-dashboard) · [How Helm works](#how-helm-works) · [Model assignments](#model-assignments) · [Skills and plugins](#skills-and-plugins) · [Updates](#updates) · [Troubleshooting](#troubleshooting)

## Get started

1. **Install Helm.** Use Codex CLI with Git-backed marketplace support. Git needs read access to the repository while it is private.

   ```sh
   codex plugin marketplace add jdlnolen/helm-orchestrator --ref main
   codex plugin add helm@jdlnolen-helm-public
   ```

2. **Open a project and select Helm.** Start a new Codex session in the project folder. Type `$`, choose **Helm** in the skill picker, then add `help` after the selected mention. The examples below write this as `$helm help`. Codex may display the qualified name `helm:helm`. Select the picker entry for each Helm command so Codex attaches the skill. Use one Helm edition per Codex profile.
3. **Try a command.** Use `$helm status` in a project with an existing README, plan, or checkpoint. Use `$helm demo` to see a fictional project first. Both work from local files. For package checks and updates, have Python 3, Git, and an authenticated GitHub CLI (`gh`) available.

[Codex plugin commands](https://learn.chatgpt.com/docs/developer-commands)

## Commands

| Prompt | Use it for |
| --- | --- |
| `$helm help` | See the available commands and choose a starting prompt. |
| `$helm status` | Read the project goal, last verified result, open question, and next action from available evidence. |
| `$helm status package` | Check the installed version, upstream revision, file inventory, and whether Codex has enabled the package. |
| `$helm demo` | Walk through the fictional Trail Notes checkpoint and dashboard. |
| `$helm plan` | Define an outcome, ordered steps, and acceptance checks for a new task. |
| `$helm work` | Carry out a bounded task you authorize and verify the result. |
| `$helm update` | Refresh the registered GitHub marketplace and verify the latest installed Helm package. |

With Helm selected, give the command a concrete outcome or point it to the evidence it should use.

```text
$helm status Read the latest checkpoint and tell me what to verify next.
$helm plan Let hikers export selected trail notes to CSV. Include an empty-selection check.
$helm work Verify that an empty selection shows a message and downloads no file.
```

## Sample dashboard

Trail Notes is a fictional project for exporting saved trail notes. The sample shows a completed three-note check and a pending empty-selection check. The dashboard puts the goal and current state first, then shows the export flow, the next action, and the evidence behind the checkpoint.

![Trail Notes dashboard showing the project goal, export flow, copyable next action, and acceptance checks](examples/dashboard.jpg)

Send `$helm demo`, or open the [interactive dashboard](examples/dashboard.html) from a local checkout. Use **Copy next action** to copy the pending check, and follow **See fixture result** to see what the completed example established. The [sample checkpoint](examples/trail-notes.md) is the text record for the same project.

## How Helm works

### From a project question to a checked result

Helm reads the project's applicable instructions and the evidence you point it to. An existing project can start with a checkpoint or plan. A new project can start with a goal and the result you want to see.

```mermaid
flowchart TD
    A["Project goal, question, or checkpoint"] --> B["Read project instructions and relevant evidence"]
    B --> C{"What do you need?"}
    C -->|Status| D["Summarize the result, open question, and next action"]
    C -->|Plan| E["Define the outcome and acceptance checks"]
    C -->|Work| F["Carry out the authorized task"]
    E -->|User approves the task| F
    F --> G["Verify the result and report any gaps"]
    G --> H["Record a checkpoint when requested"]
```

A status check leaves project files untouched. A work request can authorize changes to the project. Decisions about tools, data sharing, publication, dependency updates, or ongoing monitoring follow your instructions and the host's permissions. When an optional tool is unavailable or you decline it, Helm continues the local work you authorized.

### Resume from a checkpoint

Open the project's folder in a new Codex session, select Helm, and point `$helm status` to the last handoff or the records you want it to use. A useful handoff gives the next session the goal, the relevant files or revision, what was checked, what remains open, and where to start.

For Trail Notes, the handoff says the three-note fixture produced one header and three rows in order. The empty-selection result stays pending until someone runs that check against an implementation.

### Optional Codex-to-Claude handoff

Claude Code can review a bounded diff when your project calls for an independent read. Define the question and the files that may be shared. Codex checks the proposed findings against source before using them to change the project.

```mermaid
sequenceDiagram
    actor U as Project owner
    participant H as Helm in Codex
    participant C as Claude Code
    U->>H: Request a scoped review
    H->>H: Check tool access and permission to share the files
    alt Review authorized and Claude Code available
        H->>C: Send the approved scope and review question
        C-->>H: Return findings and evidence
        H->>H: Check findings against source
    else Tool unavailable or sharing declined
        H->>H: Continue the authorized local review
    end
    H-->>U: Report verified findings and open questions
```

See the [integration guide](INTEGRATION.md) for task-owned Claude Code sessions, local and hosted dashboards, and research sources.

## Model assignments

Use this allocation as a starting point in your project's `AGENTS.md`. Choose the exact model version and effort your client supports. Helm follows the model choices and fallback rules you set for the project or task.

| Work | Model family | Effort |
| --- | --- | --- |
| Planning, orchestration, and final verification | Codex Sol | Extra High |
| Independent code, plan, document, or evidence review | Codex Sol | Extra High |
| Complex implementation | Claude Fable | Medium |
| Complex implementation when a Fable limit is confirmed or the project authorizes fallback | Codex Astra | Medium |
| Bug fixes and small changes | Claude Opus | High |
| Small changes when an Opus limit is confirmed or the project authorizes fallback | Codex Sol | Extra High |
| Dashboard schematic design | Codex Astra | Medium |

Before handing work to another client, confirm the task's scope, what can be shared, which model and effort the host offers, and what the subscription covers. Set model and effort for the task when the client supports it. Record the requested model and the model that served when the client reports it. If you cannot verify usage or availability, report the gap. Use credits, another provider, or a different route only with your approval.

For a worker handoff, give one worker ownership of the edits and verify its results from Codex. Use the [Claude Code integration guide](INTEGRATION.md#claude-code) for the scope and permissions.

[Codex model and effort controls](https://learn.chatgpt.com/docs/models) · [Claude models](https://platform.claude.com/docs/en/about-claude/models/overview) · [Claude Code subscription access](https://support.claude.com/en/articles/11145838-use-claude-code-with-your-pro-max-or-ultra-plan)

## Skills and plugins

### Bundled with Helm

| Skill or asset | Role |
| --- | --- |
| [Helm](skills/helm/SKILL.md) | The Codex skill for help, status, demo, planning, work, and package updates. |
| [Package checker](scripts/helm_check.py) | Verifies package bytes and Codex installation state, and runs the scoped update. |
| [Trail Notes dashboard](examples/dashboard.html) | A local HTML example with responsive styles, evidence links, and a copyable next action. |

### Optional plugins and tools

Choose companion tools in your project instructions or in the current task. Install and authorize them through the client or service that owns them.

| Plugin or tool | When to use it |
| --- | --- |
| [Compound Engineering](https://github.com/EveryInc/compound-engineering-plugin) | Plan, review, or debug an engineering change using your project's engineering workflow. |
| [Compound Writing](https://github.com/EveryInc/compound-writing) | Outline, draft, or review written material using the project's voice and style guidance. |
| [OpenAI Developers plugin](https://developers.openai.com/learn/developers-codex-plugin) | Consult OpenAI documentation or work on an OpenAI API integration. |
| [Claude Code](https://code.claude.com/docs/en/overview) | Request a scoped review or authorized implementation handoff. [Helm guide](INTEGRATION.md#claude-code) |
| [ChatGPT Sites](https://help.openai.com/en/articles/20001339-creating-and-using-chatgpt-sites) | Create or update an approved hosted dashboard when a project needs one. [Helm guide](INTEGRATION.md#sites) |
| [ChatGPT Deep Research](https://help.openai.com/en/articles/10500283-deep-research-in-chatgpt) | Compare permitted sources and bring a cited research result back to the project. [Helm guide](INTEGRATION.md#research-tools) |

## Updates

Use `$helm status package` to check the installed package. Helm reads the GitHub release inventory at the current `main` commit, checks the file hashes, and asks Codex whether this edition is installed and enabled.

```mermaid
flowchart TD
    A["Request a Helm update"] --> B["Read the release inventory at a pinned GitHub commit"]
    B --> C{"Is the registered marketplace on the expected repository and branch?"}
    C -->|Yes| D["Refresh the marketplace and install Helm"]
    C -->|Source or branch could not be verified| E["Stop before refreshing"]
    D --> F["Recheck upstream and compare installed file hashes"]
    F --> G["Report the verified revision or the check that failed"]
```

Send `$helm update` when you want to refresh this edition. Start a new Codex session afterward, select Helm again, and send `$helm status package` to confirm the installed version and readiness.

## Troubleshooting

| What you see | What to check |
| --- | --- |
| Helm is missing from the picker | Run `codex plugin list --marketplace jdlnolen-helm-public` to check that Helm is installed and enabled, then open a fresh session. |
| A typed command does not attach Helm | Type `$`, select **Helm** from the picker, and add the command after the selected mention. |
| Package freshness is unknown | Check connectivity, Python 3, and GitHub CLI sign-in and repository access. Rerun `$helm status package`. |
| The marketplace source or branch could not be verified | Check the registration with `codex plugin marketplace list`. Use the GitHub source and `--ref main` shown in [Get started](#get-started). |
| The prior result is unclear | Give `$helm status` the specific plan, handoff, or test result. Ask which step is verified and which still needs evidence. |
| The dashboard preview is static on GitHub | Open the [example HTML](examples/dashboard.html) locally to try the copy button. If clipboard access is unavailable, select the next action and copy it manually. |

## Repository reference

- [Skill instructions](skills/helm/SKILL.md)
- [Integration guides](INTEGRATION.md)
- [Release inventory](release.json)
- [MIT license](LICENSE)
