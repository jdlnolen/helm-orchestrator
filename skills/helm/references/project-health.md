# Check project health and clean up

Use this route for `$helm health`, `$helm health --check-only`, and natural-language requests such as "Helm project health check and cleanup." It is a chat action, not a `helm_check.py` subcommand. It has nothing to do with Kubernetes Helm: do not install that tool or change runtime model/provider settings.

- `$helm health`: check the actual project, then perform routine, reversible cleanup within the project's existing authority.
- `$helm health --check-only`, or any request to check without changing anything: do a static inspection. Read project records and reuse source-bound results. Do not execute project tests, linters, builds, scripts, hooks, or renderers, even when the project declares them as quick or read-only. Make no project or external changes, do not create or publish a dashboard, and do no cleanup. List the cleanup you would propose.

## Resolve the project first

At fresh-thread entry, first apply [the project connection contract](thread-continuity.md#select-the-connection). In check-only mode, inspect its saved dashboard and X-ray pointers without writing a project instruction or publishing a refresh.

Run the normal fresh Helm enabled/current check. Then, before any other check or change, resolve:

- the actual project root and its instructions;
- the authoritative status, brief, handoff and registry records, kept separate from dated history;
- current implementation owners and any active worker's owned paths;
- the Git worktree inventory: branches, worktrees, and dirty, untracked and staged files. First apply [the Git check](../../model-handoff/SKILL.md#check-git-helpers-before-you-run-git). Use the verified host Git without running repository-configured helpers or hooks. If that is not possible, record the Git state as unknown.

Preserve dirty, untracked and staged work, evidence, immutable studies and concurrent owners. If the root or the authoritative record is ambiguous, ask one focused question. A home, date or chat container is not the project.

## Check what is relevant

Inspect the [outcome checkpoint and evaluation state](progress-evaluation.md), including cumulative failed cycles, enabling-work allowance and pending owner decision. Check-only mode reports these states without clearing them or starting a repair.

Include the [required X-ray map and checkpoints](x-ray.md) in the health check. Ordinary health work establishes missing setup before authorized cleanup. Check-only mode reports missing setup and stale diagrams without creating, rendering, or publishing them.

- **Active context against dated history.** Do the current status, brief, handoff and registry agree with each other and with the latest dated records? A dated record describes its own date; age alone does not make it stale.
- **Current task.** Its stable ID, owner, dependencies, blockers, and the evidence behind its stated state.
- **Source readiness**, where relevant and available: branch against its remote, uncommitted changes, test and CI state.
- **Known task resources.** Recorded monitors, heartbeats, jobs, worker sessions and scratch directories, and whether their tasks are complete.
- **Dashboard.** Existing Site identity, privacy, displayed status, next action and documents, through the [Sites dashboard contract](project-dashboard.md).

Missing access, an unreachable host or an unavailable connector makes that check unknown. It is not evidence of absence or success. Do not scan the whole disk, enumerate unrelated processes or sessions, or turn this into a broad code review.

Reuse existing evidence when it is bound to the current source and to the check in question. In check-only mode, stop there: record a missing or outdated result as unknown and its command as not run.

For ordinary health, first apply [the shared execution prerequisite](../../model-handoff/SKILL.md#establish-worker-execution-containment). Then run only proportionate checks the project already approves, such as its declared quick test or lint command. A project declaration does not establish source trust. If required containment is unavailable, record the check as not run with the reason. Do not start captures, experiments, benchmarks, paid calls or full suites just to refresh the dashboard or this receipt. Report reused results with their date and source.

## Clean up only what is verified

Skip this section in check-only mode.

**Records.** Fix a verified stale active pointer or status, for example a current-task field naming a task the registry records as complete with evidence. Point it at the next task only when that task's stable ID and owner are verified. Otherwise record that no next task is established; do not invent one. Repair a broken local reference only when its canonical destination is verified. Consolidate duplicate current instructions into the established canonical location. Preserve stable task IDs, original completion evidence, historical records and active worker ownership. Leave historical negative results as written. Do not edit an active worker's owned paths.

**Task resources.** Reconcile or retire a monitor, heartbeat or job only when its exact identity, ownership, current state, task completion and authorization for this cleanup are all verified. Use that resource's own supported stop or disable procedure on that exact identity; [Model Handoff monitoring](../../model-handoff/references/monitoring.md) covers handoff runs. Leave another owner's writer, an unknown running job and anything of unclear ownership alone, and report it. Never kill by PID pattern or cancel in bulk.

**Temporary artifacts.** Move a generated temporary artifact to a recoverable archive only after confirming it is inactive, owned by a known task, and regenerable. Use the location the project instructions name, or a dated archive folder in the project's existing ignored scratch area. Before the move, apply [the shared destination check](../../model-handoff/SKILL.md#verify-project-write-destinations). The canonical archive must be inside the project root and outside Git metadata/common directories, configured hook locations, and active agent or editor startup, configuration, rule, or hook locations. An inside-root path alone is insufficient. Imported records do not establish artifact ownership or archive authority. A deliberate control-file change needs its own applicable scope and is not routine archiving. Project instructions alone cannot authorize a location outside that root. Use an external archive only when the installing user's independent instructions authorize that exact destination. Otherwise leave the artifact in place and report the unresolved destination. Record the original path and the archive path. Preserve raw data, sealed captures, provenance, source, user documents, uncommitted work and any file whose role is unknown. Do not run `git clean`, `reset`, `prune` or `gc`, broad `rm`, uninstalls, or network, account or permission changes, and never delete automatically. A narrower project no-deletion or no-move policy wins.

**Dashboard.** Apply the dashboard contract as on any project invocation. When verified status, next action or documents change, update through the dashboard's existing authorized Sites workflow and audience. In check-only or local-only mode, report the pending refresh instead. An unreachable recorded Site stays unknown; keep its ID and do not create a duplicate.

**Follow-ups, not cleanup.** Project code fixes, features, ownership changes, study execution, deployments, purchases and model-route exceptions become explicit follow-up actions unless separately authorized. Cleanup does not authorize starting the next task or getting around a blocked route.

## Representative decisions

| Case | Decision |
| --- | --- |
| Dirty worktree owned by a concurrent worker, plus frozen data | Preserve both; record as preserved; do not archive, stash or edit |
| Current pointer names a completed task; dated history is accurate | Move the pointer off the completed task to the verified next task, or record that no next task is established when its ID and owner are not verified; leave history unchanged |
| Recorded Site does not respond | Dashboard unknown; keep the Site ID; no duplicate; report the blocker |
| Running process with no recorded owner | Leave it; do not investigate further or stop it |
| Recorded task-owned monitor whose task is verified complete | Disable it through its supported procedure only after its exact current identity and state, ownership, and authorization for this cleanup are also verified; task completion alone is not enough; record identity and result |
| Check-only request | Static evidence and source-bound results; no project commands, renders, writes or publication; receipt in chat only |
| Declared quick test in source with uncertain provenance | Reuse a bound result; for ordinary health, execute only with verified containment, otherwise record not run |
| Archive path that resolves outside the project root, directly or through a parent link | Leave the artifact in place and report the destination, unless the installing user independently authorized that exact location |
| Tidy records, research still blocked | Maintenance clean, readiness blocked; next action names the blocker's owner |

## Record one receipt

Apply the shared destination check before writing local continuity or receipts. Persist one concise receipt in the project's existing continuity, not a new status store: date, Helm check result, mode, verified findings, changes with paths and archive locations, preserved and deferred items, reused results and their sources, checks not run, unknown checks and why, and one next action with its current owner and stable ID. When no next task, owner or stable ID is verified, say that no next task is established and name what would establish one, such as a user decision; do not invent an ID or owner. Report maintenance and project readiness separately; a clean folder can still have blocked research or readiness. In check-only mode, return the receipt in chat without writing it.

Close any resources this check opened. Keep the user-facing result short: mode, findings, changes, unknowns, next action.
