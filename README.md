# Helm

Helm helps you start or resume a project in Codex. Give it a goal or a task. It helps you choose a workflow, supervise the work, and record the result and next step on the project dashboard.

> **New in 0.2.6**. Optional Folder Agent managed lesson recall at planning and review checkpoints, with versioned use receipts and bounded local input. The final security gate now requires independent OpenAI Daybreak and Anthropic Claude Security reviews, without fixed reviewer models. These scans run only after development is complete, immediately before production delivery or publication to a public repository. A completed Daybreak scan with no findings needs no pasted report. Helm now checks source trust before project execution, keeps check-only health static, verifies review startup sources, and requires a bounded assignment for repair tickets. Repair assignments apply to the exact ticket content that was approved. Helm checks Git helpers before it uses Git in an imported repository, and it keeps task packets out of command arguments. Its helpers run tools only from supported host installations, give those tools a verified search path, and report incomplete package inspection. Before a push, Helm checks Git network settings and every push destination. Before it publishes imported dashboard source, Helm checks the active content. If a tool is reported as unsupported, see [Troubleshooting](#troubleshooting). Existing authorization, workflow, and other release gates still apply.

[Get started](#get-started) · [Choose a command](#choose-a-command) · [Sample dashboard](#sample-dashboard) · [How Helm works](#how-helm-works) · [Skills and plugins](#skills-and-plugins) · [Troubleshooting](#troubleshooting) · [Workflow reference](#workflow-reference) · [Model assignments](#model-assignments)

## Optional managed workflow lessons

When the owner permits it for the current project, Helm can call a verified local Folder Agent installation for managed recall at a plan or review boundary. The optional client preserves one versioned receipt UUID, passes only relevant verified guidance to authorized workers, and reports actual citations or explicit non-use once at completion. Helm carries on with the authorized task if the dependency is unavailable. Approval, current source verification and receipt ownership stay with Folder Agent. See the [boundary procedure](skills/helm/references/workflow-learning.md#optional-managed-lessons-at-plan-and-review-boundaries).

## Get started

1. **Install Helm.** You need Codex, Python 3, Git, and GitHub CLI (`gh`) signed in with read access to the [Helm repository](https://github.com/jdlnolen/helm-orchestrator). In a terminal, run:

   ```bash
   codex plugin marketplace add jdlnolen/helm-orchestrator --ref main
   codex plugin add helm@jdlnolen-helm-public
   ```

2. **Check the installation.** In Codex, type `$`, select Helm in the skill picker, and add `help` after the selected mention. The examples write this as `$helm help`. Select the picker entry for each command. Use one Helm edition per Codex profile. For a package-only check, use `$helm status package`. Look for **enabled** and **current**. If Helm doesn't appear after installation, open a fresh Codex chat and check the picker again.
3. **Pick your first prompt.** Open your project folder in Codex and select Helm.

   - **Existing project.** Use `$helm health --check-only` to see the current task, dashboard, and next step. This check reads existing evidence, runs no project commands, and leaves the project as it is.
   - **New project.** Try `$helm start a tool for tracking trail notes`. Replace the example with your goal. Helm helps you set the scope and decide how to check the result.

For project work, have the [X-ray skill](#use-x-ray-throughout-the-work) and Graphviz `dot` available on the client that runs Helm. Helm checks both before implementation. If either is unavailable, Helm keeps the task and reports the setup it needs.

## Choose a command

Use these as chat prompts. Replace the example with your project, source, or task. You can also ask in plain language with Helm selected.

| If you want to… | Try this in Codex | What to expect |
| --- | --- | --- |
| **Explore a fictional project** | `$helm demo` | The packaged synthetic Trail Notes dashboard and evidence, with no external writes. |
| **Plan a task** | `$helm plan <task>` | A proposed outcome, steps and verification plan within the current scope. |
| **Check package only** | `$helm status package` | Installed/enabled state and exact upstream package verification. |
| **Start a project** | `$helm start a tool for tracking trail notes` | A project brief with purpose, users, scope, and success criteria. Implementation follows when authorized. |
| **Adopt existing work** | `$helm import this repo and its handoff notes` | An orientation that carries forward existing decisions, source files, and work in progress. |
| **Build, fix, or write** | `$helm work fix the CSV export and verify it with the sample data` | The authorized task, assigned to the appropriate workflow, followed by verification. |
| **Continue in a new thread** | `Use Helm. Connect to the existing project/dashboard in this handoff.` | The saved project, Site and X-ray map are verified. Dashboard and diagram updates continue under the existing scope. |
| **Inspect or tidy** | `$helm health --check-only` or `$helm health` | The first is a static inspection that runs no project commands. The second can run approved checks after the source-trust check and make routine, reversible cleanup, such as fixing stale pointers or archiving confirmed temporary files. |
| **Check readiness** | `$helm status` | The installed version, upstream revision, and any blocker. With an identified project, Helm also checks its dashboard. |
| **Reconnect to a dashboard** | `$helm dashboard reconnect` | The existing Site status and link, or the access blocker. |
| **Maintain the dashboard** | `$helm dashboard refresh the next action and proof links` | Verified updates to the project's existing private Site, or setup of a missing one when authorized. |
| **Change the dashboard layout** | `$helm dashboard use Evidence desk` | The selected layout is saved in the existing dashboard source. |
| **Work on Lean proofs** | `$helm work extend this Lean theorem and update its Blueprint` | The project's Blueprint workflow, linked mathematical exposition, and proof checks. |
| **Learn Helm** | `$helm help` | This guide and the command that fits your question. |
| **Install the latest release** | `$helm update` | A scoped update of Helm through Codex's plugin manager, followed by an installed package check. |
| **Improve Helm itself** | `$helm improve record a lesson about incomplete handoff prompts` | An evidence check and, when the lesson applies across projects, a verified Helm release. |

## Sample dashboard

This Overview dashboard shows a fictional CSV export project. The export passed its sample checks. The next action is to check an empty selection before release.

![Trail Notes sample Helm dashboard with the project goal, current state, schematic, next action, recap, and verification evidence](examples/dashboard.jpg)

Open the [example HTML](examples/dashboard.html) from a local checkout to try the copy button and follow the evidence links. The example uses Helm's shared styles and synthetic task records. [Dashboard contract](skills/helm/references/project-dashboard.md) · [Five layouts and their uses](skills/helm/references/dashboard-layouts.md)

## How Helm works

### From a project question to a checked result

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

### Set the project up for a decision

For a new project, Helm uses the applicable [Compound Engineering](skills/helm/references/project-start.md#use-current-compound-engineering) workflows to clarify the outcome and plan the work. For an import, it starts with the repository, files, or handoff you select and preserves the decisions already made. A session handoff can require your confirmation after orientation. An ordinary fix in an established project can start from a clear task and a way to verify it.

Before broader implementation, Helm looks for the project's [GitHub repository](skills/helm/references/project-repository.md). It reuses the existing repository or resolves a private destination when one is needed and authorized. Review which files may be uploaded separately from creating a repository.

### Codex-to-Claude handoff

When Helm delegates coding to Claude, Codex supervises the work. Claude owns the edits for that task.

```mermaid
flowchart TD
    S["Codex supervisor<br/>Set scope and acceptance checks"]
    H["Helm Model Handoff<br/>Check authorization, Claude sign-in<br/>and worker tools"]
    P["Confirm workspace trust<br/>and the subscription route"]
    C["Claude Code worker<br/>Confirm receipt and implement"]
    U["You in the Claude app<br/>Follow progress and answer questions"]
    V["Codex supervisor<br/>Independently review the diff,<br/>run checks and save the handoff"]
    S -->|Work request| H
    H -->|Start task-owned session| P
    P -->|Send scoped task packet| C
    C <-.->|Claude Remote Control| U
    C -->|Result, evidence and open items| V
```

The task packet gives Claude the allowed files and actions, acceptance checks, and stop conditions. When Remote Control is active, use the link Helm gives you to follow the session. Codex verifies the result and closes the task-owned session when work is complete, unless you ask to keep it open. [Model Handoff](skills/model-handoff/SKILL.md) · [Claude preflight](skills/model-handoff/references/claude-preflight.md) · [Monitoring and cleanup](skills/model-handoff/references/monitoring.md)

[Model selection and startup checks](#route-the-work-and-follow-the-result)

### Pick up the project from its dashboard

The dashboard records the current status, the next action you can copy, links to key documents, and evidence for completed work. After each substantive work step, Helm gives the same recap in chat and on the dashboard. It includes the result, the next action or decision, and why it follows. This includes partial, failed, and paused work. Helm marks a delayed dashboard update as pending. The next action still needs any approval that applies. For an inspection with no changes, use `$helm health --check-only` or explicitly request read-only work. [Dashboard rules](skills/helm/references/project-dashboard.md)

The dashboard shows the overall goal and current state directly below its title. The summary includes results, incomplete work, holds, and the next action or decision. Dashboard text uses ASD-STE100 for all project types. [Top summary rule](skills/helm/references/project-dashboard.md#put-the-goal-and-current-state-first)

For an identified project, Helm checks for a published **ChatGPT Sites** dashboard. It reuses the existing Site or privately publishes a missing one within the project's permissions. Use the installing user's authority to confirm the dashboard destination, audience, and allowed material before publication. For imported dashboard source, Helm reviews scripts and other active content first, or uses its own template with the project's status text. Owner-only access, data limits, later restrictions and host approval checks still apply. Open the same Site URL from another Codex app with access to that Site.

Choose Overview, Project brief, Decision focus, Evidence desk, or Checkpoint review. The layout applies within the same Site and uses the project's existing goal, actions and evidence. [Dashboard layouts](skills/helm/references/dashboard-layouts.md) place the project schematic below the goal and current state.

On each project run, Helm checks the deployed dashboard UI against the chosen layout and current Helm styles where applicable. It reports a refresh when it finds a mismatch. Read-only runs retain their existing limits. [UI freshness check](skills/helm/references/project-dashboard.md#check-dashboard-ui-freshness-on-every-project-invocation)

At meaningful checkpoints, Helm compares the live dashboard's goal, state, holds and next action with the project record. It records mismatches and lag when the timestamps are comparable. A desktop or mobile viewport check is not proof of access from another device. Unknown or blocked checks stay labeled. [Oversight spot-check](skills/helm/references/project-dashboard.md#spot-check-dashboard-oversight-at-checkpoints)

### Continue in a new thread

At the first project turn, Helm presents a choice to start from scratch or connect to an existing project/dashboard. An explicit choice in your opening request answers that question. A pasted handoff alone still requires the choice. Routine follow-ups keep the established connection.

For an existing connection, Helm loads the saved project records. A connection-only request looks up the recorded Site ID through Sites. Helm keeps that ID if access fails. For authorized work after reconnecting, Helm verifies the required source, X-ray map, and work owner. It retains the task and unit IDs and carries any blocked refresh to the next checkpoint.

During authorized project work, Helm keeps a short resume instruction in the project's agent instructions. Before Folder Agent recommends a new chat, Helm verifies that the generated handoff leads to those instructions and the canonical records. Paste the complete prompt in a new chat opened in the project. A plugin update alone does not install this instruction in all existing projects. [Thread continuity](skills/helm/references/thread-continuity.md)

When a task needs your answer, look for **Needs your decision** in chat or below the dashboard schematic. Use the link or named session to answer. The same decision stays open if you change threads.

## Skills and plugins

Helm checks the Engineering, Writing, and Mathematics catalogs at launch. It checks other tools when the selected workflow uses them, including on the client that runs a worker. [Dependency checks](skills/helm/references/dependency-preflight.md)

### Bundled skills

| Skill | What it does |
| --- | --- |
| [Helm](skills/helm/SKILL.md) | Selects a workflow, checks project readiness, and connects the project records. |
| [Model Handoff](skills/model-handoff/SKILL.md) | Allocates coding work, checks access and the subscription route, supervises the worker, and verifies the result. |
| [Project Dashboard Upkeep](skills/project-dashboard-upkeep/SKILL.md) | Updates the dashboard's status, next action, documents, and evidence at verified checkpoints. |
| [Helm Update](skills/helm-update/SKILL.md) | Handles `$helm update` for installation and `$helm improve` for evidence-backed plugin changes. |

### Planning, writing, and continuity

| Skill or plugin | When Helm uses it |
| --- | --- |
| [Folder Agent](skills/helm/references/thread-continuity.md) | Keeps the project brief, checkpoint, and resume prompt together across threads. Its helper checks Compound Engineering on the active client. |
| [X-ray](skills/helm/references/x-ray.md) | Maintains the project map and work-unit schematics during substantive work, including Helm maintenance. Graphviz `dot` renders the diagrams. |
| [Compound Engineering](skills/helm/references/project-start.md#use-current-compound-engineering) | Frames and plans new work. Helm selects the applicable CE skills for implementation, debugging, review, and lesson capture. |
| [Compound Writing](skills/helm/references/compound-writing.md) | Handles substantial drafting, revision, and editorial review. For example, use `cw-draft` for notes and `cw-line-edit` for sentence-level edits. |
| [Hemingway](skills/helm/references/compound-writing.md#use-hemingway-as-an-editor) | Makes a focused cutting pass. Compound Writing's `cw-hemingway` can substitute when the request permits. |
| [Humanizer](skills/helm/references/writing-standard.md#use-with-other-writing-workflows) | Checks prose when the project selects that skill. Follow the project's style and preserve technical meaning. |
| [Ogilvy guide](skills/helm/references/compound-writing.md#use-ogilvy-for-marketing-and-persuasive-writing) | Supplies Helm's packaged lens for marketing and persuasive writing, including relevant proposed editorial panels. |
| [Self Improve](skills/helm/references/workflow-learning.md#learn-from-an-owner-correction) | Reviews a correction or recurring problem and proposes a specific change for the owner to confirm. |

### Research workflows

| Skill, method, or engine | When Helm uses it |
| --- | --- |
| [Compound Mathematics](skills/helm/references/compound-mathematics.md) | Handles conjectures, proofs, formalization audits, and experiment preparation. It calls Attack Hard Problems for difficult investigations. |
| [Attack Hard Problems](https://github.com/jdlnolen/attack-hard-problems) | Structures uncertain investigations around competing explanations, tests that tell them apart, and independent checks. It owns the scope and shared run budget. |
| [AutoResearch](skills/helm/references/compound-mathematics.md#select-a-research-workflow) | Runs repeated research rounds within a finite budget. Use the loop in the installed Attack Hard Problems skill or the experiment harness specified by the project. |
| [GEPA](https://github.com/gepa-ai/gepa) | Optional optimizer for an editable candidate with a dependable evaluator and useful feedback. It uses the same research budget and leaves final verification separate. |
| [Lean and the project Blueprint](skills/helm/references/lean-blueprint.md) | Connect Lean declarations to written statements, proof explanations, and dependencies. Use the project's Blueprint skill or its `leanblueprint` workflow. |
| [MathJax, KaTeX, and local LaTeX tools](skills/helm/references/compound-mathematics.md#render-mathematical-text-from-latex) | Render mathematical notation in dashboards and documents with the project's web renderer. Compile requested PDFs with its local LaTeX tools. |

Check the installed Attack Hard Problems skill for AutoResearch and GEPA support. For mathematics, prepare experiments by default. Execution needs task-specific authorization and a finite budget. [Research workflow rules](skills/helm/references/compound-mathematics.md#select-a-research-workflow)

### Host and project tools

| Tool or service | When Helm uses it |
| --- | --- |
| [Claude Code, Remote Control, and tmux](skills/model-handoff/references/monitoring.md#own-a-durable-session) | Claude Code runs the task. Remote Control lets you follow it and answer questions. Helm can use an isolated tmux session for durable supervision. |
| [GitHub and GitHub CLI](skills/helm/references/project-repository.md) | Identify and verify the project's repository. Helm also uses GitHub to check plugin releases. |
| [ChatGPT Sites](skills/helm/references/project-dashboard.md) | Reconnects to the existing dashboard or uses the Sites skill to build and publish an authorized private dashboard. |
| [Codex in-app browser](skills/helm/references/project-dashboard.md#check-dashboard-ui-freshness-on-every-project-invocation) | Checks dashboard layout, navigation, and access from the current client. |
| [ChatGPT Pages and Library](skills/project-dashboard-upkeep/SKILL.md#keep-actions-and-documents-usable) | Resolve existing documents and snapshots when those services own the dashboard's references. |
| [Codex Automations](skills/model-handoff/references/monitoring.md#continue-after-the-active-turn) | Supports authorized worker monitoring after the turn ends. An authorized schedule can also [watch model releases](skills/helm/references/model-evaluation.md#watch-provider-releases). |
| [Every Skill Library](https://skills.every.to/) | Find skills and check the selected package's manifest. |
| [Skill Creator](PLUGIN.md#publish-a-change) | Build and validate skills during tooling maintenance. |

Project instructions can select additional tools and document services, such as Notion for project records. Helm follows the selected service's source, revision, and access rules. [Document review](skills/helm/references/document-review.md)

### Dependency checks and official updates

Helm checks its own package, then [the dependencies it uses](skills/helm/references/dependency-preflight.md). This includes the Engineering, Writing and Mathematics catalog providers and selected tools such as X-ray or Sites. A matching Helm version does not verify those packages. Unknown evidence remains labeled unknown.

When an upstream change affects Helm, the [official integration procedure](skills/helm/references/upstream-workflows.md#make-an-official-functionality-update) requires review, verification, updated onboarding, publication and a checked installation. Pending or deferred functionality remains visible. Read-only status checks report it without starting unrelated source work.

At checkpoints, each used Compound workflow records its native learning result, an ineligible reason or a capture blocker. The next phase reuses applicable lessons. This does not require an empty learning file after every task.

## Troubleshooting

| What Helm reports | What to do |
| --- | --- |
| **Outdated or modified Helm** | Run `$helm update`, then `$helm status` to verify the new installed package. |
| **Freshness unknown** | Check GitHub access and connectivity, then rerun `$helm status`. Helm runs `codex`, `gh`, and `git` only from supported host installations. These include the system directories, Homebrew, MacPorts, `~/.local/bin`, and the standard Windows installers. The official Codex npm package works from a standard global npm or nvm location with a supported native Node. If a tool is reported as unsupported, install it in one of these locations and add that directory to `PATH`. Helm does not run copies from a project, a virtual environment, or `node_modules/.bin`. Helm does not run Windows batch wrappers. Programs that these tools start use a limited search path of verified tool directories and system directories. Helm leaves out a directory that contains an unverified `git` or `gh`. It also ignores inherited Git and Node overrides, such as `GIT_DIR`, `GIT_SSH_COMMAND`, `GIT_ASKPASS`, and `NODE_OPTIONS`. Keep Git credentials in your normal Git or GitHub CLI configuration. Helm starts its checks with an absolute path to a trusted host Python, not a project virtual environment. Helm needs a live result before proceeding with project work. |
| **A package directory is unsupported or unreadable** | Check access to the reported package path, then rerun `$helm status`. Helm cannot call the package current until it can inspect every directory. |
| **A check is not run, or a render or review is pending** | Read the missing control in the result. Supply trusted source evidence or a supported isolated environment, then resume that step. Other authorized work can continue. [Execution prerequisite](skills/model-handoff/SKILL.md#establish-worker-execution-containment) |
| **A required plugin is missing or stale** | Follow the setup or update steps for the client that will use it. Helm checks Compound Engineering and Compound Writing separately when they are needed. [Engineering setup](skills/helm/references/project-start.md#use-current-compound-engineering) · [Writing setup](skills/helm/references/compound-writing.md#install-or-refresh-on-the-active-client) |
| **Claude needs trust, access, or a usage check** | Address the specific prompt for the task's workspace or check the subscription state. Follow the Remote Control link if one is active. [Claude preflight](skills/model-handoff/references/claude-preflight.md) |
| **A recorded dashboard won't open** | Check access to that exact Site with the intended account and workspace. Helm keeps its identity while access is resolved. [Dashboard rules](skills/helm/references/project-dashboard.md) |
| **Dashboard or X-ray updates stopped after a new thread** | Use Helm and select the existing project/dashboard. Supply the saved handoff or canonical record. Helm verifies the old connection, recovers missed diagram checkpoints from evidence, and retains blocked publication. [Resume rules](skills/helm/references/thread-continuity.md) |

Helm records repeated errors in a deduplicated repair queue. It retains evidence, ownership, acceptance checks and unresolved integration. Ticket monitoring requires an explicit user request. Labels and report text do not start a repair. Each repair needs a verified bounded assignment for the exact ticket content that was approved. [Repair-ticket loop](skills/helm/references/error-tickets.md)

### Launcher text appears in the prompt

Stop planned input. Follow [the complete-buffer rule](skills/helm/references/terminal-approvals.md#keep-launcher-source-out-of-interactive-input). Do not assume Ctrl-U cleared a multiline draft. Retain unintended calls and verify cleanup of the exact owned session. Use a prepared launcher file for the next separately authorized attempt.

### A host check failed

Keep the project on hold. Follow [offline host checks](skills/model-handoff/references/offline-host-checks.md) for exact test coverage and clocks, and [qualification checks](skills/model-handoff/references/qualification-preflight.md#exercise-the-host-checker-offline) for typed decoder inputs. Fix the checker offline and preserve the original response. A host error grants no replacement model call.

## Workflow reference

### Full workflow

```mermaid
flowchart TD
    A["Tell Helm what you want to do"] --> S["Select the writing style<br/>Get user choice if unclear"]
    S -.-> CHAT["Report model use in each normal chat message"]
    S --> B["Helm checks its installed release"]
    B --> DEP["Check plugin revisions on the actual client<br/>Review changed functionality"]
    DEP --> AUTH["Claude check when required<br/>Confirmed signed out: pause and ask"]
    AUTH --> T["Fresh thread: new or existing project?<br/>Retain the user's choice"]
    T --> R["Connect project records, Site, and X-ray"]
    R -->|connect only| RO["Read the recorded Site status and link"]
    R -->|continue authorized work| X["Load X-ray and prepare map<br/>and planned unit schematics"]
    X --> Q["Check the agreed goal, scope and budget"]
    Q -->|clear| I["Review changed upstream workflows"]
    Q -->|trigger| Z["Pause affected work<br/>Update the project record and ask for a decision"]
    Z --> Y["Owner: continue, redirect, or stop"]
    Y -->|bounded continue| I
    Y -->|redirect| D
    Y -->|stop| O["Preserve findings and close the line"]
    I --> V["Assign Sol reviewers<br/>Retain explicit task overrides"]
    V --> C["Read lessons and choose a workflow"]
    C --> D["Frame or adopt a project<br/>start · import"]
    C --> E["Carry out a task<br/>work"]
    C --> F["Inspect or maintain<br/>health · dashboard"]
    D --> J["Verify a checkpoint and evaluate learning"]
    E -->|qualification batch| BATCH["Check every planned call<br/>before any provider call"]
    E -->|other executable work| TRUST["Check source trust and containment<br/>Unavailable: not run or pending"]
    F -->|ordinary executable check| TRUST
    TRUST -->|worker task| W["Bounded startup<br/>Verify gates and task receipt"]
    TRUST -->|verified project check| J
    BATCH --> W
    W --> J
    J --> K["Native compounding for each used Compound workflow<br/>Record captured, ineligible or blocked"]
    K --> Q
    J --> G["Refresh X-ray and echo the recap in chat and on the dashboard<br/>Save review state, next step, and resume pointers"]
    K --> G
    E --> P["Marketing and persuasive text<br/>Ogilvy lens and relevant proposed panels"]
    E --> HE["Focused editing<br/>One Hemingway pass with meaning intact"]
    HE --> J
    P --> J
    E --> H["Mathematical work<br/>Compound Mathematics and project Blueprint"]
    H --> J
    F --> G
```

### Route the work and follow the result

For coding, Helm checks Claude Code on the authorized host. If Claude is confirmed signed out, Helm pauses implementation and publication and asks you to sign in or explicitly select Codex. It rechecks authentication after you return from sign-in. No answer leaves the task paused. An unknown check is not a signed-out result. [Signed-out rule](skills/model-handoff/references/claude-preflight.md#pause-when-claude-is-confirmed-signed-out) Before handing off work, it checks workspace trust, the subscription route, and the installed Compound Engineering plugin. The worker invokes the selected engineering skill before editing. Codex supervises the work and verifies the changes and tests. One worker owns implementation. [Handoff workflow](skills/model-handoff/SKILL.md) · [Claude preflight](skills/model-handoff/references/claude-preflight.md)

### Model assignments

Use these suggested defaults as a starting point in your project instructions. The installer’s actual model allocation and permissions govern each task. Resolve availability and included usage on the active host.

| Role | Model | Effort |
| --- | --- | --- |
| Planning, orchestration, monitoring and final verification | Codex Sol 6.1 | Extra High |
| Independent code, plan, protocol, document and evidence review | Codex Sol 6.1 | Extra High |
| Complex implementation | Claude Fable 5.2 | Medium |
| Bug fixes and small changes | Claude Opus 5.6 | High |
| Complex implementation after a confirmed Fable quota limit or a permitted route failure | Codex Astra 6.1 | Medium |
| Small fixes after a confirmed Opus quota limit or a permitted route failure | Codex Sol 6.1 | Extra High by default |
| Project schematic design for dashboards | Codex Astra, with the release resolved on the host | Medium |

Helm requests `gpt-6.1-sol` for Sol, `claude-fable-5-2` for Fable, and `claude-opus-5-6` for Opus. Verify availability and effort controls on the active host before each launch. Before an Astra implementation fallback, Helm verifies that the host offers the 6.1 target. If that target is unavailable, Helm reports the blocker and keeps the handoff pending. For schematic design, Helm checks which Astra release the host supports. Helm records the requested model. It records the served model when verification is available. [Model allocation](skills/model-handoff/SKILL.md#allocate-the-work) · [Project schematic rules](skills/helm/references/project-dashboard.md#put-the-project-schematic-below-the-goal-and-current-state)

Use [model evaluation](skills/helm/references/model-evaluation.md) to compare a new release with its predecessor and the current assignment on included subscription usage. An authorized release watch reports comparisons for the owner’s decision. For repeated corrections or a request to reflect, [Self Improve](skills/helm/references/workflow-learning.md#learn-from-an-owner-correction) proposes a small change for owner confirmation.

For timed worker tasks, Helm prepares and tests a [bounded startup driver](skills/model-handoff/references/bounded-startup.md). The shared helper accepts a host adapter and project configuration. It verifies a fresh state before each input and requires actual task receipt. Trust, the subscription route and the original deadlines retain their gates. Cost status and remaining usage are optional. A [requested usage check](skills/model-handoff/references/claude-preflight.md#check-model-usage-in-claude-code) uses the native `/usage` screen. An unknown meter alone does not change the handoff route. Unknown screens or uncertain delivery stop input. For exact command limits and cleanup evidence, use the [handoff audit contract](skills/model-handoff/references/handoff-audit.md).

Helm records the route, requested and served model, task acknowledgment, result, cumulative attempts and stalls in the existing run record. Usage readings are optional, and unknown usage does not block unrelated work. After a startup failure, Helm permits one qualified repair or permitted fallback within the remaining budget and deadlines. A second failed startup still stops for evaluation. Helm asks one priority question only for confirmed, unresolved contention over the same specific allowance. [Run observations](skills/model-handoff/references/monitoring.md#record-route-receipt-and-result-observations) · [Bounded repair](skills/model-handoff/references/bounded-startup.md#decide-one-bounded-repair-after-a-failed-startup)

When Helm gives you a **Claude Remote Control** link, use it to see the worker's progress and answer its questions. At completion, Helm verifies the result, saves the handoff, and closes the task-owned session unless you ask to keep it open. Monitoring after Codex yields requires a verified heartbeat for that task and a reachable host. [Monitoring and session cleanup](skills/model-handoff/references/monitoring.md)

### Use X-ray throughout the work

Helm always uses [X-ray](skills/helm/references/x-ray.md) for substantive project work and plugin maintenance. It includes planning, coding, research, writing, dashboard upkeep, and resumed work. No separate opt-in is needed.

Helm loads the X-ray skill from the verified client installation and reuses the project's canonical map. A project copy of the skill needs explicit authority for its exact, verified source. Helm checks saved render commands again before use. When a map is missing, Helm establishes it. Before edits, it renders the map and planned schematics for the scoped units. Codex updates each unit after verification, then renders before the next completed unit. Blockers, review fixes, completion, and handoffs also retain diagram checkpoints.

Changed project diagrams are published with the existing dashboard. New threads keep the same map and pending updates. Read-only checks inspect the map and report gaps without writing or publishing. A missing skill or renderer leaves the required setup pending before implementation.

### Stop and evaluate when work drifts or progress stalls

At a work checkpoint, Helm checks whether the work still serves the agreed goal. If work changes direction, Helm pauses the affected work. It records what happened, why the findings matter or have limits, and what is needed next and why. It puts the owner decision in the existing project record, dashboard and handoff within their normal access limits. [Outcome evaluation](skills/helm/references/progress-evaluation.md)

Helm keeps a compact outcome, budget and next-decision checkpoint in the existing project record. It separates evidence about your goal from enabling work such as tools, tests, dashboards and custody records.

By default, Helm stops for evaluation after two work cycles with only enabling work, two unsuccessful startup or implementation attempts, or a proposed second unplanned supporting layer. A declared stop, held boundary, exhausted allowance or infeasible expansion also stops the affected work. You can set different operating limits prospectively; frozen scientific rules and data holds remain in force.

Helm then presents the findings, limits, spent effort, value of the next step, and a cheaper alternative. It requests a decision to continue with a bound, redirect, or stop. The pending question and cumulative state survive a new thread. It uses the existing records and a short evaluation, without building another control system. [Outcome evaluation guard](skills/helm/references/progress-evaluation.md)

At the first hold from a frozen protocol rule, Helm offers an exact exception, a cause-class rule, or keeping the rule, with the consequences of each. Original records and consumed attempts stay. A rule or pause-scope change needs your concrete decision. Independent, already-authorized work continues only when it does not depend on the held allowance, binding, consent or project boundary. [Frozen-rule choices](skills/helm/references/progress-evaluation.md#offer-choices-at-the-first-frozen-rule-hold)

### Keep human review tied to a version

For plans, protocols, decision documents, and shared drafts, Helm records human review separately from test results and work permission. New agent text starts as `pending`. Explicit human evidence establishes `reviewed` or `endorsed` for an exact revision and scope. Changed text and affected conclusions return to `pending`; the earlier record stays available. An endorsement does not authorize proposed work, and already-authorized work does not need another approval merely for this record.

Before a shared revision, Helm reads the current source and preserves human edits and authorship information. It prefers targeted suggestions, keeps the same document link, checks conflicts, and reads the saved result. A proposed change stays distinct from an accepted change. These rules use existing services and records. [Human review and document revisions](skills/helm/references/document-review.md)

### Use Sol reviewers

Run the full code security sweep only at the end of a development cycle, immediately before production delivery or publication to a public repository. Installation into an active production client is production delivery. OpenAI Daybreak and Anthropic Claude Security independently review the exact final candidate. A native completed Daybreak scan with no findings is sufficient for the OpenAI review. Helm records the scan and its match to the candidate, and records file-level source coverage as unknown when Daybreak does not show it. The Claude Security plugin or its official on-demand repository scanner can supply the Anthropic review, with complete coverage. Before a review client starts, Helm checks candidate instructions, settings, hooks, plugins, and MCP files. It keeps the candidate as read-only data outside startup discovery. The review stays pending if this boundary cannot be verified. Sol reconciles both results and gives final approval. Internal builds, fixes, tests, acceptance checks, and private development proceed with the gate pending. They do not start a provider scan. Keep native Security Guidance hooks active and retain their applicable evidence. These hooks are an additional safeguard and do not replace the Anthropic review. High and critical findings block final delivery until corrected. Record the gate state on the dashboard and X-ray. [Mandatory code security sweep](skills/helm/references/security-sweep.md)

Helm assigns independent reviewers to Sol 6.1 at Extra High by default. This includes reviews inside Engineering and Writing workflows. Separate contexts and reviewer lenses provide independent perspectives. An applicable explicit task or reviewer override retains its stated scope, including a user-selected lower effort. A request for named Fable or Astra reviewers overrides this default for that review. [Reviewer allocation](skills/helm/references/reviewers.md)

When a task needs several reviews, Helm shows each recommendation and its evidence before the summary.

### Check source trust before running project code

Helm uses one [execution prerequisite](skills/model-handoff/SKILL.md#establish-worker-execution-containment) for workers, project checks, renderers, ticket reproductions, and document builds. Trusted work that you already authorized keeps its normal path. For source with lower or uncertain trust, Helm needs verified limits on files, network, credentials, Git, and outputs. Without those limits, Helm records the check as not run or keeps the render or review pending. In an imported or uncertain repository, Helm also [checks Git helpers](skills/model-handoff/SKILL.md#check-git-helpers-before-you-run-git) before it reads Git state, stages, commits, or pushes. If a helper cannot be verified, Helm reports the Git state as unknown. Before a fetch or push, Helm also checks the settings that control the connection. Before a push, every effective destination must match the authorized repository. Otherwise the push stays pending.

### Select the writing style

Helm uses ASD-STE100 for messages, workflow guides, progress records, handoffs, and dashboard text. This includes short updates during creative or academic projects.

Creative content, such as scripts and stories, uses its creative style. Academic content, such as articles and grants, uses its academic style. If the choice is unclear, Helm sends a question to you before it writes the text. It gives workers the same rule.

Each chat update includes a word check. This includes verb meanings and parts of speech. [Writing rule](skills/helm/references/writing-standard.md)

### Read the model-use line

Each normal chat message includes the models used and what they did since your latest message. The line includes Helm's work and any worker or reviewer activity supported by evidence. If the actual model is unknown, Helm says so. Each new message you send starts a new reporting window. [Model-use rule](skills/helm/references/writing-standard.md#report-model-use-in-chat)

### Write and edit

For writing, try `$helm work revise this draft for its intended readers`. Helm checks [Compound Writing](skills/helm/references/compound-writing.md) against its official upstream before the writing task, then selects a skill. It uses `cw-scribe` for open-ended writing, `cw-draft` for a draft from notes, and `cw-line-edit` for sentence-level revision. Mixed tasks keep the engineering workflow for implementation and use Compound Writing for the prose.

For marketing and persuasive writing, Helm also uses its packaged [Ogilvy guide](skills/helm/references/compound-writing.md#use-ogilvy-for-marketing-and-persuasive-writing). Try `$helm work review this sales page and propose a Compound Writing panel`. Helm includes Ogilvy in a relevant proposed panel, then follows the panel confirmation step. Explicit reviewer choices, Sol allocation, and academic and creative styles remain in force. The guide works without the separate `$cw-ogilvy` skill.

### Use Hemingway for focused editing

Ask `$helm work edit this draft with Hemingway` to cut excess words while keeping facts, sources and your chosen style. Helm uses the installed [Every Skill Hemingway](https://skills.every.to/skills/hemingway), or Compound Writing's `cw-hemingway` when the standalone skill is unavailable and your request permits that alternative. Select one editor for each pass. Relevant panel proposals can include Hemingway under the existing confirmation rules. The standalone skill must be installed on the client that uses it. [Editor route](skills/helm/references/compound-writing.md#use-hemingway-as-an-editor)

### Qualification and mathematics

Mathematical work also needs an enabled Compound Mathematics installation. Helm reports missing dependencies and preserves the task. For mathematical work, use [Compound Mathematics](skills/helm/references/compound-mathematics.md). Reuse the project dossier and Blueprint. Prepare experiments without executing them. Keep formal verification separate from statement correspondence.

For Lean proofs, Helm loads the project's Blueprint skill when available or follows its existing `leanblueprint` guide. The proof worker keeps statements, proof explanations, declaration links, and dependencies aligned with the Lean source. Verification uses the project's Lean and Blueprint build commands, declaration checks, and a review of the mathematical statements against the compiled declarations. [Lean and Blueprint workflow](skills/helm/references/lean-blueprint.md)

For qualification batches, follow [the all-entrant preflight](skills/model-handoff/references/qualification-preflight.md). A mismatch blocks every first dispatch. Disabled files stay in the exact inventory. Preflight failures and provider calls have separate records. The helper does not replace the project adapter or prove live isolation.
Mathematical text keeps its LaTeX source. Dashboards and documents show it through the project's MathJax or KaTeX renderer, and requested PDFs compile with local LaTeX tools. Before a build with contributor-controlled or uncertain files, Helm checks containment and the installed tool's safe options. This also applies to writing-only tasks. Helm checks rendered equations on desktop and phone layouts. It reports unsupported macros and missing assets with the source still visible. Typesetting does not prove a mathematical claim. Helm adds no renderer itself; an existing dashboard adds one during its own authorized update. [LaTeX rendering](skills/helm/references/compound-mathematics.md#render-mathematical-text-from-latex)


### Show data for every outcome

Helm requires [data visuals](skills/helm/references/data-visuals.md) whenever a project uses or produces data. Show input coverage and observed outcomes, including failed, negative, inconclusive or partial results. Keep figures in reports and the existing dashboard, with sources and limits. If measurements are unavailable, show the verified availability or failure state and mark the measurement plot pending. X-ray maps remain required and do not replace data plots.

### Keep Helm current

Every Helm invocation checks the enabled installation against the files listed for the latest published revision. Use `$helm update` to install that release. During substantive workflow selection, Helm uses the current CE or Writing catalog. When the verified revision changes, it reviews the relevant new and changed skills and integrates applicable routing changes at a safe checkpoint. [Upstream workflow review](skills/helm/references/upstream-workflows.md)

Helm reads relevant project lessons before work and evaluates new lessons after verified fixes, review corrections, and completed units, including checkpoints within a long task. It invokes the current `ce-compound` when the evidence qualifies, records the result, and applies it to the next phase. Confirmed writing preferences follow `cw-save` and its rules. [Learning checkpoints](skills/helm/references/workflow-learning.md#compound-project-lessons-throughout-work)

If a lesson improves Helm across projects, `$helm improve` carries its evidence into a scoped plugin update. Helm can prepare the change and publish or install it only with the maintainer’s applicable authority and when the files are free of another writer. Keep personal evidence in the owning project. [Helm Update](skills/helm-update/SKILL.md)

For maintainers, see the [release checklist](PLUGIN.md#publish-a-change), [component responsibilities](INTEGRATION.md), and [model comparison procedure](skills/helm/references/model-evaluation.md). The guide ships with each plugin release and is checked as part of building the release inventory.
