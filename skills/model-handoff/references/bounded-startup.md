# Complete bounded startup before implementation

Use this contract for every new or resumed task-owned Claude Code startup through Helm. It prevents manual orchestration from consuming a task's prompt-delivery window. It applies to any project, selected Claude worker, supported terminal, and declared time or evidence cap. Native Codex workers retain their own host preflight. Keep the [Claude preflight gates](claude-preflight.md) and the project's actual protocol together.

Before startup or task continuation, apply [the confirmed signed-out stop](claude-preflight.md#pause-when-claude-is-confirmed-signed-out). Retain its pending user choice and original clocks. A signed-out result is not a quota limit or permission to continue in Codex.

## Default subscription-only policy

Use `Config(usage_policy="subscription_only", ...)` for new Helm adapters. It accepts either `idle` or `ready` without opening `/usage`. The current observation must verify trust, the subscription route (`subscription_verified=True`), and the expected model and effort. Do not query or require credit-setting evidence. Both `credits_off` and remaining allowance may stay unknown. Unknown cost status does not block startup. A known enabled paid route (`credits_off=False`) still stops; never invent a true field to pass a gate. Bind route evidence to the actual account, host and session, and invalidate it after relevant changes.

The helper keeps `strict` as its API default for existing adapters and explicit protocols. The usage-screen sequence below describes that legacy policy. Existing adapters must migrate explicitly and pass offline checks. A new policy does not reopen a closed attempt or clear an evaluation hold. The helper plans startup only; the host supervises actual limits and the Sol/Astra transition under [Claude preflight](claude-preflight.md#use-the-subscription-without-a-remaining-usage-gate).

For exact tool limits, task acknowledgment and immutable cleanup records, apply the [handoff audit contract](handoff-audit.md). A prompt echo is not its acknowledgment.

For qualification or comparison batches, complete [the all-entrant preflight](qualification-preflight.md) before any provider call. Recheck before each dispatch. Keep disabled-file drift and actual provider attempts separate.

## Prepare before the timed launch

Apply [the Git check](../SKILL.md#check-git-helpers-before-you-run-git) before you use Git to prepare or identify the checkout. Prepare the exact checkout, immutable task file, expected model and effort, required workflow instructions, and source identity. Keep the task file owner-only, outside the package, and bound to its recorded digest. Give the session an opaque label. Do not put task contents, private context, or a descriptive task name in the arguments of the client, a wrapper, or tmux. Resolve known task authority and retain any applicable exact-workspace trust grant. Prepare the task-owned session, observation adapter, control code, and evidence destinations. Verify required skills and tools before spawning the timed worker. For an interactive Claude/Remote Control route, verify that the actual child receives the task-owned terminal on stdin and stdout. A wrapper with `stdin=PIPE`, or Python source supplied through a heredoc on stdin, can leave the child without a terminal. Check the actual child, even when its parent has a PTY. Use a prepared script file when the child must inherit terminal stdin. Do not feed launcher source through the interactive PTY. Follow [the complete-buffer rule](../../helm/references/terminal-approvals.md#keep-launcher-source-out-of-interactive-input) before any planned control. A TTY check alone does not prove safe input routing. Preserve the supported terminal transport through every subprocess layer. A read-only print route is a separate supported mode and does not establish an interactive worker or Remote Control session.

Perform this preparation before the startup clock only when the owning protocol allows it. Otherwise charge it to the existing clock. Preserve every declared clock origin and absolute deadline. A repair does not move a deadline, create a retry allowance, or reopen a closed attempt. A fresh session still needs current, session-bound trust and route evidence before its first model request.

## Use one bounded host driver

When startup needs several terminal exchanges, use a task-owned host driver instead of a model turn for each screen or key. The driver owns one exact PTY or isolated tmux session. Bind it to the recorded host, process lifetime, workspace, and run ID. It observes only that task. Keep one implementation owner and the normal permission mode.

Use the bundled [startup helper](../../../scripts/worker_startup.py) for the reusable transition logic, with a host adapter and project configuration. Its `Driver.step` plans an action, `confirm` checks a fresh capture, and `record_input` records the actual send attempt. The `run` entry point performs that sequence for a synchronous adapter. An async or native-tool adapter must retain the same sequence and evidence; it must not adopt unrelated handles. The adapter supplies current terminal captures and supported input controls. `Driver` and `run` cannot preempt blocking capture, send, or sleep callbacks. The host must bound those calls by the earliest applicable deadline and retain any required independent watchdog and cleanup. A timeout during send leaves delivery uncertain and never permits prompt replay. Configuration supplies paths, immutable task digest, applicable grants, model controls, deadlines, and evidence limits. Keep project names, scientific authority, data paths, model quotas, and UI coordinates out of shared logic. Do not invent host API calls.

Use this bounded state sequence for the legacy strict policy:

| Observed state | Permitted next action |
| --- | --- |
| Recognized trust prompt | Use an explicit applicable grant for that exact workspace, or retain one pending user question |
| Idle task-owned prompt | Submit the local `/usage` control once; record its actual result |
| Usage view still loading | Observe within the remaining time; send no model prompt |
| Recognized usage page | Capture evidence and use only supported navigation needed to inspect the actual limit and credit fields |
| Usage and credits verified | Close the usage view through its supported control and observe the idle prompt again |
| Idle prompt with all gates clear | Submit one short pointer to the immutable task file through supported stdin or the task-owned session input |
| Recognized busy screen after the task was sent | Observe only until the digest-bound receipt or original limit. Do not send the prompt again. |
| Task receipt observed | Verify the full scope and required workflow load, then record implementation as started |
| Unknown screen, denial, or pending tool question | Stop input and report the concrete state; retain the existing deadline |
| Deadline or evidence cap reached | Stop only the owned worker, preserve evidence, and leave the failed attempt closed |

Before every input, capture the terminal again and confirm that the session identity and expected state still agree. After input, observe its result before selecting another action. Do not replay a whole key sequence against a saved screen. Do not accept a tool or Edit permission merely because trust was authorized. Do not repeat a task prompt when delivery is uncertain; reconcile the actual receipt first.

Under the legacy strict policy, the usage gate uses the selected model's included allowance and credit-continuation evidence for the CLI's actual route. An account label, zero session cost, status-line estimate, or model header cannot establish it. Unknown allowance or credits keeps the gate closed. Do not enable Fast mode, paid fallback, API credentials, or credits to make startup pass.

## Keep the driver inside the original limits

Use the host's monotonic clock and the original startup, worker, and batch deadlines. Bound every wait and input by the earliest applicable deadline. Bound captures, output, evidence, and navigation counts. Stop on a repeated screen without useful progress rather than sending an unbounded sequence. Keep safe native observations as data in the existing run record; avoid repeated model-driven copies of full terminal transcripts.

On resume, supply the remaining cumulative input/observation allowance, the original absolute deadlines, and the recorded `prompt_attempted` state. A new `Driver` does not renew the task budget. Preserve consumed counts in the existing run record and verify the host's resume path before admission. If no allowance remains, keep startup blocked.

Record trust, usage, credit, prompt submission, prompt receipt, and first workflow-load times separately. A successful input call proves input submission only. A session header or Remote Control URL is not proof that Fable received the task or served an implementation response. Retain requested and observed model and effort as separate fields. Unknown backend effort stays unknown. Record the receipt result in `task_ack` under [the shared observation fields](monitoring.md#record-route-receipt-and-result-observations).

If a gate needs a user answer, preserve that one question and the current state. The clock keeps its declared behavior. If it expires, stop and preserve the attempt. Continue independent preparation within its own authority; do not extend the clock, bypass a gate, or classify a preflight failure as quota exhaustion.

## Decide one bounded repair after a failed startup

Use this decision when a startup or handoff ends without an acknowledged task. Record it in the existing run record with [the shared observation fields](monitoring.md#record-route-receipt-and-result-observations).

1. **Preserve the failed attempt.** Keep it closed. Keep its evidence, consumed counts and original deadlines. Increment `attempts.startup_failed` once for this actual startup.
2. **Find the cause from evidence.** Inspect the captured real transitions of the owned session. Where available, run the actual adapter offline against those captures. An offline check is evidence only. It does not grant a new live attempt, a replay or a retry. Do not build a new adapter for the repair.
3. **Keep the stops.** A repair cannot pass a confirmed signed-out stop and its pending user choice, a platform or underlying denial, a pending user question, a pending evaluation, or an expired deadline or allowance. When delivery is uncertain, reconcile the actual receipt. Never replay the prompt.
4. **Select at most one next route.** Select a qualified repair of the same route, or a direct fallback that [automatic route recovery](claude-preflight.md#recover-a-blocked-claude-transfer-automatically) already permits. A repair is qualified only when the captures identify the cause, the fix passes offline against the same captures, and the remaining authority, budget and original deadline cover the attempt. Otherwise stop and report the cause.
5. **Respect the evaluation guard.** Offline diagnosis, a classifier check and the repair decision are not startups. They do not change `attempts.startup_failed`. A live startup through the repaired route or a permitted fallback is an actual startup in the same cumulative history. When the second actual startup ends without a verified task acknowledgment, the [outcome evaluation](../../helm/references/progress-evaluation.md#check-the-stop-triggers) trigger applies. Do not launch a third startup. Do not reset a counter.
6. **Record the decision.** Record repair, direct fallback or stop, the cause and evidence, and the `task_ack` result of the next live startup. Increment `attempts.repairs` for a repair decision. Keep the protocol's own provider-attempt and dispatch accounting unchanged.

A repaired driver does not reopen the failed attempt or move its deadline.

## Verify the reusable path before live use

Test the transition logic with recorded captures for the actual client version and mock terminal input. Verify the host wrapper's actual terminal binding as well as the transition logic. Cover loading and paginated usage, unknown or changed screens, stale captures, and wrong session identity. Test missing trust and known enabled credits. Under subscription policy, unknown credits and quota must allow one prompt; under strict policy they must stop. Test deadline expiry, evidence caps, uncertain delivery, and duplicate-prompt prevention. Demonstrate the same logic with at least two project configurations. A passing mock does not authorize a live attempt or prove current account state. Before live use, verify the actual adapter's timeout and cleanup behavior under the applicable limits.

Have [Sol reviewers](../../helm/references/reviewers.md) inspect the exact driver, configuration, observations, and stop rules before the live attempt. Follow the project's review and release gates. Use a distinct authorized attempt when a previous namespace is closed. Verify actual live task receipt and workflow loading within the original bounds. Record the result in the existing run and continuity records, then continue [monitoring](monitoring.md) and required X-ray/dashboard checkpoints.

## Distinguish busy from idle after task submission

A working Claude terminal can display an empty input line while its spinner, hooks, or tools are active. Do not classify the whole screen as idle from that line alone. Check recognized permission/error states first. After a recorded prompt attempt, classify current recognized worker activity as `busy` before applying the idle-screen test. Use current task-owned captures, not old scrollback or a spinner word in quoted text. `busy` is observation-only and does not prove receipt or completion. Before a prompt attempt, `busy` stops with `unexpected_busy`.

The shared helper accepts this state from Helm0.8.18. Resolve and verify the actual installed helper before adapter admission. An adapter that emits `busy` must fail its offline admission check if that state is absent from `worker_startup.STATES`. Do not leave an adapter pinned to an older cache while changing its states.

Offline verification must include the actual adapter classifier and recorded post-submit busy screen, not only hand-written Observation values. Test an empty prompt during activity, idle before submission, prompt echo versus receipt, permission prompts, unknown modals, changed identity, original deadlines, observation caps and no replay. Keep route evidence bound to the actual session. Cost status may stay unknown under subscription policy. A passing classifier check does not verify process supervision, transport, cleanup or live inference.
