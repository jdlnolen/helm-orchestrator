# Monitor a model handoff

Use [Helm's writing rule](../../helm/references/writing-standard.md) for progress messages and work records. Pass the writing choice and any pending question to each resumed supervisor.

Before a thread change, retain the run record, actual process handles, and pending dashboard/X-ray updates in [Helm's resume state](../../helm/references/thread-continuity.md#preserve-the-resume-state). The next supervisor verifies these records and the connection choice before resuming work. A new chat does not establish worker cessation or an active heartbeat.

Codex remains the supervisor. Claude's Remote Control remains the place where the user can see the worker and answer its questions. Codex mirrors actionable events into the planning chat.

## Own a durable session

Prepare and verify the [bounded startup driver](bounded-startup.md) before launching a timed worker. Record the original startup deadline and gate timestamps in the existing run record. The driver handles recognized startup screens within the current grants and stops input on unknown states or genuine permission questions.

Choose an available supervision path on the authorized host. A tool-owned PTY supports active-turn monitoring only unless its lifetime has been verified. For work that must survive the Codex turn or a later heartbeat, use a dedicated tmux server if installed, or a verified equivalent durable background runner. Do not leave a heartbeat pointing to a terminal that may disappear when the turn ends. Never attach to an existing user session.

Give each run a unique, opaque ID and an authorized, owner-only scratch directory outside committed source and the package. Store the task packet and `run.json` there with owner-only access. Record the packet digest. Do not use a project, customer, or task name in the ID or session label. Use a dedicated tmux socket name such as `model-handoff-<unique-id>` and a matching session name. Do not use the user's default tmux server. Before launching, supply a minimal task-owned tmux config with:

```tmux
set-option -g remain-on-exit on
set-option -g history-limit 20000
```

This preserves a pane's output and exit status even if the worker exits. Start the isolated server with that configuration, the project as its working directory, and the worker's argument vector. Check the host's tmux syntax first. Prefer `subprocess.run([...])` or correct shell quoting when constructing commands. Do not put a prompt, task packet, or private context in any argument vector. This includes the tmux command, its child command, and each wrapper. Record ownership before sending any implementation prompt.

Useful read-only inspection commands, with the run's exact identifiers substituted:

```bash
tmux -L "<socket>" capture-pane -p -t "<session>:0.0" -S -200
tmux -L "<socket>" display-message -p -t "<session>:0.0" '#{pane_dead}|#{pane_dead_status}|#{pane_current_command}'
```

Retain a bounded local snapshot when an event changes. Do not copy raw terminal logs containing private code into chat or a shared repository. Send supervisory input only at an observed idle prompt with no pending user question, or to interrupt this task when required. Before sending input, capture the pane again and check that its state still matches. Send text through the session input. With tmux, load a task-owned buffer from stdin with `load-buffer -`, paste it with bracketed paste, and then send Enter separately. Use `send-keys` for control keys only, because its text is a command argument.

A successful send is not proof that the complete assignment arrived. Prefer a short pointer to an authorized task file for long packets. Verify the received text or the worker's complete readback of the referenced scope, ownership and prohibitions before relying on the assignment; use a read-and-acknowledge step when receipt is uncertain. If a packet was truncated, interrupt only the task-owned worker, inspect what it did, preserve its changes and resend through a short file pointer or verified paste. Verify the replacement before continuing. Recovery does not authorize answering a pending user question or permission prompt.

Do not rely on detecting keystrokes in the user's remote app. On another host, report that the local process is unreachable instead of guessing its state.

`claude --bg`, `claude agents --json`, `claude logs <id>`, and `claude stop <id>` are alternatives only when present and tested on that host. Check their compatibility with Remote Control before choosing them. When listing agents, filter to the recorded task ID and report only that task. Do not inspect unrelated sessions to find something to monitor.

## Retry a handoff safely

Use one dispatch ID for the same task ID, exact task revision, and intended recipient. Use the existing run record to retain that identity, the phase, the native session, and the result of each send. Keep send, worker acknowledgment, host release, and verified result as separate events. Use the [host send guard](handoff-audit.md#reserve-each-send-before-delivery) in new audited Claude handoffs.

If the send result is missing, first inspect the exact task and native session. If the journal proves receipt, continue from that phase. If evidence is missing or conflicts, preserve the reservation and pause the affected work. An idle prompt, missing process handle, or a timeout does not prove non-delivery. For a transport that offers idempotency, reconcile first and reuse the same transport key for that phase. For other routes, a new send attempt needs positive evidence that the previous attempt did not deliver the instruction and did not start work. Preserve the old receipt, attempt history, and deadline. Close or release the previous writer and verify the release before you assign a replacement. If ownership is unknown, preserve the work and ask for a decision.

## Persist a small supervisor record

Use `run.json` as a Codex-maintained record, not an authority that overrides actual process or test evidence. Keep the supervisor as its only writer. Include:

```json
{
  "task_id": "unique-run-id",
  "project": "/absolute/project/path",
  "worker": {"client": "claude", "requested_model": "claude-fable-5-2", "requested_effort": "medium"},
  "observed_model": null,
  "observed_effort": null,
  "session": {"kind": "tmux", "socket": "unique-socket", "name": "unique-session"},
  "remote_url": null,
  "phase": "starting",
  "last_observed_at": null,
  "last_progress_at": null,
  "checkpoint": "task-owned handoff path",
  "pending_issues": [],
  "last_notified_event": null,
  "heartbeat_id": null
}
```

Add the host, task scope or branch identifier, quota evidence, verification results, and stop reason when useful. Record route, receipt and result observations with [the optional fields below](#record-route-receipt-and-result-observations). Write each process, pane or session identifier into the record as soon as a tool returns it, before rendering, summarizing or paging that tool's terminal output; a truncated display can otherwise lose the only handle. Keep stored output bounded. Use the [handoff audit contract](handoff-audit.md) when exact command or cleanup evidence is required. Process wrappers must use separate immutable start/exit records; they must never overwrite the host supervisor record. Retain the descendant snapshot separately before exit. Store no tokens or credentials. Use atomic record updates and keep this planning chat as the single supervisor. A heartbeat must reconcile a transition already in progress rather than launch a second fallback. In a resumed Codex turn, read this record and project continuity first, then check the actual process and files. Do not treat the record's phase as proof of current activity.

### Record route, receipt and result observations

This is the one definition of these fields. Other Helm contracts link here. All fields are optional. An older record without them stays valid. An absent field means unknown. It never means zero, false or none. The example shows field shapes; write a value only when evidence supports it.

```json
{
  "route": {"provider": "anthropic", "plan_route": "first-party subscription", "pool": "unknown", "pool_evidence": null, "as_of": null},
  "paid_continuation": {"app_setting": "unknown", "enabled_by_this_run": false},
  "task_ack": {"state": "unknown", "at": null, "evidence": null},
  "result": {"state": "pending", "at": null, "evidence": null},
  "attempts": {"line": "outcome or workstream ID", "startup_failed": 0, "implementation_unaccepted": 0, "repairs": 0},
  "stalls": [{"from": null, "to": null, "cause": "unknown"}],
  "usage_readings": [{"value": "as displayed", "scope": "unknown", "source": "native client display", "as_of": null, "meaning": "unknown"}],
  "idle_capacity": {"state": "unknown", "evidence": null, "as_of": null}
}
```

- **Model and effort.** Use the existing `worker.requested_*` and `observed_*` fields. The observed value is the served identity from a startup header or supported status. Keep backend effort `unknown` unless the client reports it.
- **Route and pool.** Record the provider and plan route actually observed for this session. `pool` is a short non-identifying label, such as `claude-subscription-1`. Set it only from explicit evidence that two runs draw on the same specific allowance: a provider observation or an explicit owner confirmation. Record that allowance's scope (model-specific or account-wide) in `pool_evidence`, with its window and reset time when known. A shared authentication label, the same plan route or the same account alone is not that evidence. Two accounts can use the same route, and one account can have separate model and account allowances. Keep a model-specific limit and an account-wide limit as separate pools. Never store an account email, account ID or token. Never inspect unrelated sessions or scan accounts to establish a pool, and do not make a usage query a prerequisite. Without that evidence, keep `unknown`.
- **Paid continuation.** `app_setting` stays `unknown` unless the app shows its state. Sign-in or a subscription route does not prove it is off. `enabled_by_this_run: false` records only that this run turned on no paid setting.
- **Task acknowledgment.** Use `acknowledged`, `not_acknowledged`, `uncertain` or `unknown`. Acknowledged requires the worker's verified readback of scope, ownership and prohibitions under the [handoff audit contract](handoff-audit.md). A prompt echo or successful send is not acknowledgment.
- **Result.** Use `pending`, `accepted`, `partial`, `rejected` or `timed_out`. `accepted` requires host verification of the scoped acceptance checks. A worker's completion claim stays `pending`.
- **Attempts.** Counts are cumulative for one line of work across run IDs, workers, threads and policy changes. Copy them from the previous record. `startup_failed` counts only actual live startups that end without a verified task acknowledgment, including startups through a repaired route or permitted fallback. Offline checks and repair decisions do not change it. `implementation_unaccepted` counts attempts that end `partial`, `rejected` or `timed_out`. `repairs` counts repair decisions. A repair, a new run ID or a new driver never resets them. These counts do not replace a protocol's own provider-attempt or dispatch accounting. The [outcome evaluation guard](../../helm/references/progress-evaluation.md) reads these counts.
- **Stalls.** Record each confirmed stall interval and its cause: long tool or test, permission or question, quota, lost connection, host unavailable, or unknown. A missed check is not a stall.
- **Usage readings.** Optional. Record a native reading, an owner report, or the result of a [requested or diagnostic usage check](claude-preflight.md#check-model-usage-in-claude-code). Do not add a startup check or repeat a query just to fill this field. Record the scope, source, observation time, reset time when shown, and what the value means. Do not compute a utilization rate without a known allowance. Token or quota use alone is not productivity; acknowledged tasks and accepted results are the productive output.
- **Idle capacity.** `true` only when evidence shows an available route and authorized ready work that no run is using. `false` when an authorized run uses the pool or a confirmed limit applies. Otherwise `unknown`. Do not add a check only to find unused capacity.

Keep these observations in this record and the project's existing continuity. Do not create another ledger, scheduler, or polling loop for them.

## Record an owner decision

Use the existing run or project continuity record. Give each blocking question a stable decision ID and retain its task ID, question, reason, paused scope, and owning answer route. Keep the question open until the owning session records an answer or cancellation. Retain that event as evidence. Reuse the same decision ID in new threads and in the dashboard's [decision view](../../helm/references/project-dashboard.md#show-what-needs-your-decision). An answer authorizes only the action it covers. Apply any remaining gates and release work only in the owning workflow.

## Recover a lost session handle

A missing or unsaved handle does not prove the process exited. Before restarting or resuming, look for the exact task-owned process using recorded evidence: its unique task, socket or session name, argument vector, working directory and start time. Query for that identity specifically and report only matches; do not list or inspect unrelated processes, tmux servers or Claude sessions to find a candidate. When one live match is established as task-owned, record its identifiers first. Then reuse it, or stop it through the cancellation procedure below and verify cessation before replacing it. Preserve its edits and the user's. If ownership or cessation cannot be established, report that and do not launch a second writer in that worktree.

## Observe and classify

At meaningful checkpoints, apply [the outcome evaluation guard](../../helm/references/progress-evaluation.md). Distinguish enabling activity from declared outcome evidence. Repeated unprompted starts or unaccepted source attempts retain their count across new run IDs. When a trigger is reached, stop further launches and automatic repair branches, preserve the owned work, and retain the owner's pending evaluation question.

For terminal approval noise, follow [terminal approvals](../../helm/references/terminal-approvals.md): use completion waits and read-only observation for status; reserve input for an actual bounded exchange. Changing the supervision route never bypasses a denied input or a pending user answer.

During an active turn, inspect every 20–30 seconds, adapting to useful activity. Keep individual waits at or below 60 seconds so the user can steer. Terminal output, worker checkpoints, tool completion, and relevant diff changes are evidence. Spinner animation and an open process alone are not meaningful progress. Avoid reading an entire repository or rerunning tests on every poll.

| Observed event | Supervisor action | User notification |
| --- | --- | --- |
| Concrete work or tests advancing | Update progress and current phase; at verified fixes, review corrections, or completed units, apply the [learning checkpoint](../../helm/references/workflow-learning.md#compound-project-lessons-throughout-work) and publish a dashboard milestone when one is reached | Concise normal progress updates |
| A real decision, permission prompt, or blocking question | Mark `needs_user`, preserve the question's identity, keep observing | Once per new issue, with a brief question and the live Claude link |
| The user answers in Claude and work resumes | Clear that issue and return to `running` | Brief resolution only when useful |
| Confirmed included quota blocks Opus | Checkpoint and stop the old writer, then transfer small work to Sol under preflight | Report the limit and fallback |
| Confirmed included quota blocks Fable | Mark `quota_limited`, checkpoint and stop the old writer, follow Astra handoff | Report the limit and fallback |
| Worker reports paid-credit continuation | Interrupt only this task's worker and preserve state | Report immediately; do not accept credit prompts |
| Error or unexpected exit | Preserve output and classify the failure | Notify once, with the concrete problem |
| No meaningful progress for roughly 10 minutes | Inspect whether a long tool, test, permission, or lost connection explains it; record a confirmed stall interval and cause in `stalls` | Notify only for a confirmed stall or required action |
| Worker claims completion or becomes idle | Inspect diff and run acceptance checks | Completion only after verification |

A workspace-trust prompt before Remote Control connects follows [Claude preflight](claude-preflight.md#resolve-workspace-trust-once-in-the-actual-scope); preserve its exact scope and use the planning chat when no live link exists. An ordinary input prompt is not automatically a question, and an idle CLI is not automatically finished. Detect actual AskUserQuestion/permission content or the worker's explicit request. Summarize only the detail needed for the user's decision. Deduplicate using the issue's normalized text or stable identifier, state, and session. Persist the last notification so a new heartbeat does not repeat it.

The user intends to answer Claude questions in the Claude app. Mirror pending questions in Codex with the live link, then wait for evidence of the answer. Never approve permissions, choose a design preference, or reply to Claude on the user's behalf merely because monitoring detected a prompt. If the user answers in Codex and asks to relay it, recapture the pane and forward it once only if that exact question is still pending. If already answered in Claude, do not duplicate it. For an Astra question presented here, the user's response here is sufficient authorization for one exact relay to that Astra task; no Claude link applies.

### Coordinate known quota contention

Contention exists only when explicit `pool` evidence shows that two authorized runs share one allowance, and a confirmed limit or a known allowance constraint means both cannot proceed. Record it with a timestamp in each affected run record or project continuity that Helm is already authorized to update. Record unknowns with their as-of time.

- Different or unknown pools are not contention. Unknown usage is not a quota limit and does not block unrelated authorized work.
- Ask the owner one priority question only for actual, unresolved contention. Name the competing runs, the evidence and the consequence of each order. Runs outside that contention continue within their own authority.
- Do not switch accounts, accept paid continuation, add a credential or inspect unrelated sessions to resolve contention. A confirmed limit still follows the quota rows above.

## Cancel one writer before a fallback

Record the task pane's PID (`#{pane_pid}`) and its owned descendant processes and process groups using the host's supported process inspection. Preserve PID start times or equivalent identity evidence so a reused PID cannot target unrelated work. Capture a scoped checkpoint before interruption when practical.

Send an interrupt to this task's foreground work, then inspect the owned process tree. An idle Claude process may remain alive, but its tool processes must have stopped and it must no longer have implementation work in flight. If necessary, terminate only processes or groups whose task ownership is still established. Do not select options on a quota menu, signal an unrelated server, or assume closing a pane stopped detached descendants. If process inspection is denied or ownership is uncertain, report that limitation and do not launch a competing writer.

After cessation is verified, apply [the Git check](../SKILL.md#check-git-helpers-before-you-run-git) before you read Git state. Then preserve the current scoped diff, relevant task-created untracked files, test results, and remaining work. Keep the user's changes. Do not stash, reset, clean, or create a commit just to transfer ownership. Give Astra this post-cancellation checkpoint. An automated heartbeat must observe the recorded cancellation/handoff phase before attempting a transition.

## Close a completed task's session

After acceptance and ownership release, save the handoff, current changes, verification results and any resume identifier before shutting down. At the task-owned interactive prompt, use the client's supported graceful exit (such as Claude's `/exit`) and wait for the process's actual exit result. An idle prompt, completion message or sent exit command is not proof that the session closed. Do not abandon active tool work or an unresolved user question to make a task appear finished.

Verify that the recorded Claude process and its task-owned tool descendants have stopped, using their recorded identities and the cancellation procedure above when necessary. Preserve explicitly authorized ongoing services and report them separately. Stop only this run's monitor, PTY or isolated tmux resources after preserving the receipt; never close another project's session, the user's terminal, a default tmux server or unrelated Claude processes. A user-requested keep-open session is an explicit exception recorded in the handoff.

Record the observed exit status and cleanup result, disable the completed run's heartbeat, and clear its active Remote Control URL. A retained URL or resume identifier is historical, not a live connection. If exit or descendant cleanup cannot be verified, report that precise limitation and keep cleanup pending rather than claiming the session is closed.

## Continue after the active turn

An idle Codex chat does not continuously poll. When a real task needs monitoring after yielding, use the Codex app's `automation_update` tool to register a heartbeat on the same planning chat. Discover its current schema, check for an existing heartbeat for this run, and update it rather than creating duplicates. Begin at about two minutes if supported. After two quiet observations, back off to five minutes, or ten during a known long operation, to conserve the ChatGPT allowance that Astra may need. Return to the shorter interval after a meaningful event. Use supported intervals and tell the user the effective cadence. A scheduler is periodic observation, not an instant alert channel. A registered heartbeat may publish dashboard milestones only within its existing authority, following Helm's [dashboard progress rule](../../helm/references/project-dashboard.md#publish-progress-during-authorized-work); do not create or shorten a heartbeat just to refresh the dashboard.

Use Sol 6.1 (`gpt-6.1-sol`) at Extra High effort for monitoring when the heartbeat controls support it. If it inherits the chat model or lacks explicit model controls, verify what can be verified and report the limitation. Do not edit persistent defaults or create a standalone cron/new chat as a workaround. If the heartbeat tool is unavailable, state that only active-turn monitoring is available. The execution host must be awake and reachable for local observation and Remote Control; this workflow does not change sleep settings. A missed check is not evidence that a worker stalled. Reconcile actual state when the host returns and verify the live Remote Control connection before reusing its URL. Report a dead link instead of reposting it as active.

Example heartbeat prompt, replacing paths and identifiers with this run's concrete values:

> Monitor only the model-handoff run recorded at <absolute run.json path> on <authorized host>. Read its task packet and current project continuity. Inspect the exact task-owned session read-only, then reconcile actual activity with the supervisor record. The user answers Claude questions through the live Claude Remote Control session. Notify in this Codex chat only for a new blocking question or permission request, failure, confirmed stall, quota event, required action, or verified completion. Include the live Claude link when relevant. Stay quiet when nothing meaningful changes and do not repeat pending issues. Do not answer questions or approve actions for the user. Use the preflight recovery rule for a separately permitted route-failure transfer. Otherwise perform the previously authorized Fable-to-Astra quota transition only after confirmed quota exhaustion. Verify cessation of the old writer in either case. Preserve all current changes. Verify the diff and relevant tests before calling the task complete. Update the run record and disable this heartbeat when supervision is complete. Never monitor unrelated sessions or use paid credits.

After creating the heartbeat, check the returned identifier and registration status and record its ID. Leave platform notification settings unchanged unless requested. When all work is verified, disable the heartbeat with the supported update operation. Retain an actionable unresolved issue until the user or worker resolves it. Do not silently discard monitoring when a background process remains active.

At a repeated failure, apply the [repair-ticket loop](../../helm/references/error-tickets.md). Retain its signature and issue link in existing continuity. A filed ticket does not clear an evaluation hold.

A confirmed signed-out host first follows [the explicit user-choice stop](claude-preflight.md#pause-when-claude-is-confirmed-signed-out). Preserve that pending question across monitor checks and new chats.

For a rejected or failed Claude transfer, use [automatic route recovery](claude-preflight.md#recover-a-blocked-claude-transfer-automatically) and the [bounded repair decision](bounded-startup.md#decide-one-bounded-repair-after-a-failed-startup). Reconcile the exact rejection and old-writer state before automatic local fallback. Do not repeat a route-choice question when local work is already permitted. A pending evaluation and any denied underlying operation remain blocked.
