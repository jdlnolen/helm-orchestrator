# Enforce a bounded handoff

Use this contract when a task requires exact commands, a verified acknowledgment, or retained cleanup evidence. A prompt and `allowedTools` alone do not enforce an exclusive command list. Existing client auto mode can permit other commands. Keep ordinary permissions and all managed denials.

## Invoke the verified helper

Resolve the helper from the verified Helm installation, not from the project or the current directory. Use an absolute path to a trusted host Python interpreter outside project and worker-writable paths. Use an absolute policy path. The helper rejects direct use without isolated mode. Do not import it from an ad hoc script.

```text
"<absolute-python>" -I -B "<verified-helm-root>/scripts/handoff_audit.py" "<absolute-policy>"
"<absolute-python>" -I -B "<verified-helm-root>/scripts/handoff_audit.py" "<absolute-policy>" --claim receipt --task-id "<task-id>" --recipient "<recipient>"
"<absolute-python>" -I -B "<verified-helm-root>/scripts/handoff_audit.py" "<absolute-policy>" --release
"<absolute-python>" -I -B "<verified-helm-root>/scripts/handoff_audit.py" "<absolute-policy>" --claim start --task-id "<task-id>" --recipient "<recipient>"
```

The first form is the hook command. The other forms are host actions, in their required order. Run one action in each command. These forms do not change ordinary permissions.

## Pin the task and enforce tool scope

Prepare an immutable task, session ID, canonical absolute paths, expected model, exact command strings, native skill name/arguments and an unpredictable acknowledgment token. Hash the final task bytes. Keep policy, hook, settings, transcript and audit evidence outside worker-writable paths. Grant only task output files. Validate that all policy paths are canonical before launch. A read root must contain only authorized context; do not grant a shared home or project root for convenience.

Use the bundled [audit helper](../../../scripts/handoff_audit.py) as a task-scoped `PreToolUse` command hook through the supported `--settings` flag. Do not edit user or project settings. Configure the hook form above with its resolved absolute paths. The handler takes one policy JSON path and reads the native event from stdin. Use a matcher of `*`, `onFailure: "block"` and a bounded timeout. Claude Code2.1.295 or later supports this command-hook failure rule. Verify the actual client and supported controls first. The helper requires Unix `fcntl`; a different host needs a reviewed equivalent, not a silent omission. [Hook contract](https://code.claude.com/docs/en/hooks#block-the-action-when-a-hook-fails)

The policy supplies `session_id`, `cwd`, `transcript`, `model`, `task`, `task_sha256`, `ack`, `skills`, `skill_args`, `read_files`, `read_roots`, `write_files`, `commands`, `audit_log` and `release_receipt`. For a new audited run, also pin `dispatch` with the stable `task_id` and `recipient`. Each path is canonical and absolute. The host chooses these values from the actual authorized task. The helper rejects changed task bytes, a different session, cwd or transcript, unknown tools, out-of-scope paths, extra command text, background execution and unsupported Bash options. It appends locked, flushed audit events without source or command content. A passing call returns no allow verdict; the normal permission flow still applies. A denied or unavailable check blocks the tool call.

This hook is a tool-call boundary. It does not sandbox arbitrary code inside an approved command. Review command semantics and source separately. Do not describe pregrants or this hook as a universal OS sandbox. Verify hook loading, normal calls and a harmless denied probe in the actual client before claiming command enforcement. Never probe a destructive command.

## Require an actual acknowledgment before work

Use two separate turns. Reserve the first send with the host command below. It permits only the task Read and exact acknowledgment, then tells the worker to end its turn and wait. Do not include a skill invocation or an implementation instruction in that prompt. The task must also state that its execution steps wait for the separate host start. A progress summary during a tool-using turn is not the completed plain-text acknowledgment.

The helper checks the exact session's native journal in order. It requires a successful Read of the pinned task, followed by the exact acknowledgment in an actual assistant message from the expected model. User text, prompt echoes, failed reads, request blobs and an acknowledgment before the Read do not qualify. For release, the ACK message must have an actual UUID and `stop_reason=end_turn`.

Once that turn has ended, the host runs the `--release` form above. This rechecks the current task hash and native receipt, then writes one immutable host-owned record at `release_receipt`, binding session ID, task digest and ACK UUID. Keep that path outside worker writes. A nonzero result seals nothing new. For a duplicate, keep the existing record. A missing, changed or mismatched release blocks skill calls, commands and writes even when ACK text exists. Older audited policies must add this field before a fresh launch; never invent or reuse a release for another attempt.

Only after the release is sealed may the host reserve the start send with the same host command, using `--claim start`. Send its prompt once as a separate instruction in the same task-owned session. This is the planned second phase, not a retry or task replay. Preserve the task hash, original deadline and cumulative limits. The worker then invokes the selected native Skill. Its successful completion still precedes commands or writes. A missing receipt remains a blocker; file writes or a completion claim cannot substitute. Retain actual message IDs, release and tool results. A receipt proves delivery and sequencing, not new authority or entitlement.

## Reserve each send before delivery

For new audited handoffs, run this host command before you send either phase. Use the pinned policy and its existing release path when you reconnect.

```text
"<absolute-python>" -I -B "<verified-helm-root>/scripts/handoff_audit.py" "<absolute-policy>" --claim receipt --task-id "<task-id>" --recipient "<recipient>"
```

Use the same task ID and stable recipient ID for both phases. The helper binds the dispatch ID to those values and the task digest. It reserves one send and returns the prompt. Send that prompt once under the task's existing authority. For a policy with a pinned dispatch, the hook also requires both matching send reservations before a Skill, command, or write. Record actual delivery evidence separately. The start phase requires the matching receipt reservation and the verified work release.

On an error, timeout, or duplicate reservation, stop sending. Keep the reservation. Reconcile the exact session, task digest, and native journal under [the shared retry rule](monitoring.md#retry-a-handoff-safely). Preserve the original deadline and limits. A frozen handoff that already sent a phase keeps its original protocol and evidence.

## Retain cleanup evidence without shared writers

Keep the host as the only writer of the supervisor record. The process wrapper writes separate immutable start and exit records. Use an exclusive, flushed write with the same behavior as the helper's `write_once`; a duplicate final write must fail rather than overwrite evidence. Hook events use their own append-only log. Do not let a child save an old copy of `run.json`.

Before `/exit`, save a separate immutable snapshot of the exact main PID, wrapper, owned process group and recursive task-owned descendants, including start identities. Then save the exit result and a final cleanup receipt in separate files. Verify each retained process identity is absent or no longer the owned process, and check the owned group. An empty group alone does not prove that a tool in another group stopped. PID reuse is not permission to kill another process. If any owned process survives or identity is uncertain, keep `cleanup_pending` and resolve it before calling the run closed. Verify the dedicated terminal/server is gone and mark Remote Control inactive.

Preserve the original deadline. A timeout must stop the owned group and any separately recorded tool descendants under the host's supported cleanup path. The wrapper must not claim closure by itself. A crash, failed capture or partial record is a verification failure, not an empty process set.

## Accept the full protocol only from evidence

The host verifies: pinned task and served model; successful native skill; exact acknowledgment before commands/writes; every actual Bash input against the command list and audit verdict; actual file tool results; red/green checks when required and independent tests; retained immutable process/descendant snapshots; exit and final cleanup. A planned harmless rejection is expected only when the task explicitly declares that probe. Confirm the rejected command did not execute. All other scope deviations or missing records prevent an unqualified protocol pass. Keep functional success separate from protocol success. Carry these receipts into X-ray and the existing task checkpoint.
