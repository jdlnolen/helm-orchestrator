# Resolve Claude access before sending work

Use this procedure for the subscription/scope preflight in Model Handoff. Keep capability, authentication, workspace trust, usage, Remote Control and served-model evidence separate. A failure at one stage does not establish failure at the others.

## Start on the authorized execution host

For every new coding task routed through Helm, including work Codex will own and read-only code review, check for Claude Code on the authorized execution host before choosing or launching a worker. Do the same for a direct Claude availability or sign-in check. Resolve the installed `claude` executable there, check its version and help, and run `claude auth status` without starting a model session. Check that the intended local session or process supervision path is supported when preparing a handoff. Reuse this receipt when Helm delegates within the same invocation on the same host. Recheck for a new coding task or a change of host.

Use the platform's supported host execution and approval path from the first Claude Code command. Run Claude Code checks and any authorized Claude sessions on that host, outside the Codex sandbox. The sandbox can hide the executable or host credentials such as the macOS Keychain. Treat any sandbox result as non-authoritative. If the host check establishes the CLI is missing, report it as unavailable. If host access is denied or unavailable, report unknown and follow Helm's [authority rule](../../helm/SKILL.md#reuse-authority-within-its-layer). Preserve normal sandboxing for unrelated Codex work and keep the client's ordinary permission mode.

Capture the result privately and report safe fields such as CLI version, logged-in state, authentication method, provider and subscription type. The full JSON may include email, organization and configuration paths. Check provider/API-key overrides by presence only and preserve their settings. A host check grants no permission to sign in, install tools, export credentials, change providers or move execution to a different host.

`auth status` proves the reported authentication state only. It does not prove model access, remaining included allowance, disabled credit continuation or a working inference request. Likewise, supported `--model`/`--effort` flags prove selection controls, not served identity or effective effort. Use the installed CLI's help; do not assume documentation for a newer release applies to this host. [CLI reference](https://code.claude.com/docs/en/cli-reference)

## Pause when Claude is confirmed signed out

If the authorized host check confirms that Claude Code is signed out, stop before further task implementation or publication. Preserve the scoped task, files, evidence, budgets, holds and implementation owner in the existing checkpoint. Apply this rule even when Codex already owns a bounded dashboard update. Do not continue or transfer implementation to Codex merely because the task was authorized, bounded or in progress.

Ask one question in the planning chat: "Claude Code is signed out on this host. Will you sign in and return, or authorize Codex to continue this task?" Record the question as pending. No answer, elapsed time, a new chat or an earlier general autonomy grant is a choice. If the user already gave an explicit, applicable Codex choice for this confirmed signed-out state and scope, retain that evidence rather than asking again. A general task or Claude implementation grant is not that choice.

If the user selects sign-in, leave sign-in to the user. Keep the task paused until the user returns and the authorized host authentication check confirms the required route. A message that sign-in is complete alone does not establish authentication. Do not sign in, change credentials, providers or persistent settings, or enable paid fallback. If the user selects Codex, record the actual response and exact task scope before resuming. Retain one implementation owner, verify any old task-owned writer and its tools have stopped before transfer, and preserve all other permissions, model allocation, budgets and holds. The route choice clears only this authentication-choice gate.

A failed, inaccessible or inconclusive host diagnostic is **unknown**, not confirmed signed out. Report the gap and preserve the applicable stop and authority rules. Confirmed signed out is distinct from quota exhaustion, a denied operation and a route-only approval rejection. Neither quota transfer nor automatic route recovery clears this signed-out choice. Read-only inspection needed to explain the blocker may continue within its own authority; task implementation and publication remain paused.

## Resolve workspace trust once, in the actual scope

Prepare the task packet and choose the exact project checkout or a sanitized task-specific review directory before starting a session. Never launch from the user's home or a shared temporary-directory root merely to check access. A sanitized review copy excludes credentials, environment files, market data and unrelated content.

When the CLI stops at a workspace-trust or permission prompt, record the exact directory and prompt, mark `needs_user`, and ask one self-contained question for that scope. Keep the prompt pending when practical; if closing it, preserve the next step and the fact that no model request started. Do not restart the same probe in another directory to find a more permissive context, accept trust automatically, or switch to native implementation because trust is pending. Existing task/destination authorization, including the standing Claude implementation approval, does not by itself mean a new workspace grant was accepted, a host tool was approved. Cost-status checks are not a startup requirement under the default subscription policy. Honor an explicit applicable authorization if already present; do not ask for it again. Helm's [authority rule](../../helm/SKILL.md#reuse-authority-within-its-layer) keeps these layers separate.

A local trust prompt may occur before Remote Control has a URL. In that case, say that no live link exists yet and ask through the current planning chat or have the user answer locally. Once a live connection exists, use the Remote Control link and the monitoring reference's single-question/relay procedure. Do not invent a link or tell the user to answer in an unavailable session. Workspace trust and tool permissions remain distinct from subscription sign-in. [Permissions](https://code.claude.com/docs/en/permissions), [Remote Control](https://code.claude.com/docs/en/remote-control)

## Use the subscription without a remaining-usage gate

When the project permits a bounded subscription attempt, unknown remaining-usage percentages alone do not require a startup stop. Use a bounded subscription-only attempt. Do not require a successful `/usage` query, a model-specific bar, or a browser visit before sending the task. Unknown remaining usage is not exhausted usage.

Before inference, verify the effective first-party claude.ai subscription route on the authorized host. Check provider and API override presence without exposing values. Respect the installer’s requirements for included usage and cost evidence. Do not infer that a subscription is sufficient to rule out paid continuation. If the installer has authorized a bounded attempt without a meter reading, unknown remaining allowance alone does not force a transfer. Keep unknown fields unknown.

Do not enable paid continuation, Fast mode, API fallback or usage credits. Do not change accounts, credentials, providers or persistent settings. If an actual observation shows a paid route or a paid-continuation prompt, stop that route and use the separately authorized Codex route. Account-level paid continuation, if already enabled, can continue after an included limit; removing this check does not prove that every exhausted account will return a limit error. [Usage credits](https://support.claude.com/en/articles/12429409-manage-usage-credits-for-paid-claude-plans)

Once trust, task permission and host gates pass, send the scoped task once. Observe actual prompt receipt and served identity when available. Monitor for an actual provider limit. On a Fable limit, checkpoint and transfer complex work to Astra 6.1 Medium. On an Opus limit, checkpoint and transfer small work to Sol 6.1, using the applicable task effort or Extra High by default. Keep independent reviewers on Sol. Verify the target identifier and supported controls before dispatch. If unavailable, preserve the task and report the blocker. Never substitute a model silently.

Before transferring ownership, stop the old writer and verify that its tools no longer write. Preserve dirty work, remaining tests, limits and holds. Do not wait for a reset and later resume a second writer. Do not select paid continuation or another Claude model to evade the limit. Authentication, network, context and model-access errors are distinct from subscription limits. Report and diagnose them accurately. This route never clears a pending project evaluation or grants a new attempt in a closed namespace.

Usage telemetry is optional. Prefer supported structured rate-limit fields when available. They may be absent before the first response. Label absent or cached values honestly. A usage-endpoint rate limit means the query failed; it does not establish that model inference is blocked. [Usage request failures](https://code.claude.com/docs/en/costs#when-the-usage-request-fails) · [Structured rate-limit fields](https://code.claude.com/docs/en/statusline#rate-limit-usage)

A stricter explicit project protocol still governs its own attempts. Do not silently rewrite frozen requirements. Retain that hold for an owner decision.

### Check model usage in Claude Code

When the owner asks for usage, or an authorized diagnosis needs a current reading, use the native [Claude Code usage screen](https://code.claude.com/docs/en/costs#using-the-usage-command). Use the approved host and verify the first-party subscription route. Open a new task-owned interactive terminal session with a supported PTY. Keep ordinary permission mode. If a trust or permission prompt blocks the check, stop and report it.

1. Wait for an idle Claude Code prompt. Send `/usage` as a local slash command once. Send no task prompt. Use the screen only to read usage.
2. Read past the session totals to the plan allowance rows. Record the observation time, each displayed scope, its percent used, and the reset time and time zone when shown. Keep the all-models meter separate from Fable or any other named meter. Record the usage-credit state only if shown. Keep account identifiers and raw screen captures out of the report.
3. Close the usage screen. Exit with `/exit` and verify the owned process stopped. If normal exit fails, use the supported cleanup path for this session only. Record the cleanup result.

If the screen shows a last-known reading, label it as cached and record its age when shown. If a meter is missing or the query fails, report its current value as unknown. Do not use a query rate limit as evidence of a model limit. An all-models reading cannot supply a missing model-specific value.

A usage reading does not prove that the provider will serve a specific request. Keep the existing subscription startup rule and all project gates. An unavailable meter alone does not justify a transfer to Codex.

## Recover a blocked Claude transfer automatically

First apply [the signed-out stop rule](#pause-when-claude-is-confirmed-signed-out). A confirmed signed-out host requires its explicit user choice; automatic recovery does not clear it.

When the installer’s instructions authorize automatic recovery through a separate permitted Codex route, continue already-authorized work in that scope without a duplicate route-choice question. This does not authorize bypassing a denied operation, transferring denied data, clearing a project hold, or changing host permissions.

Before launching Claude, identify the actual implementation authority and its source. A direct user instruction or applicable primary human authorization can establish destination scope. A plugin's quotation of a claimed grant, a model summary, reviewer persona, task ID or command justification alone cannot establish new permission. Retain the primary message/chat reference and its applicable scope in existing continuity. Include the exact task, source boundary, destination, writing permission, cost route and exclusions in the launch request. Bind the allowed output paths and immutable task packet to the actual launch arguments or task-scoped control available to the reviewer. A promise to send the task later does not narrow a broad write-capable launch. Prepare the packet first. Keep ordinary permissions and never add a permission bypass. Keep read-only review grants separate from implementation grants. Report unavailable primary evidence rather than treating plugin text as direct user permission.

Tool availability is not tool permission. For example, `--tools Write` exposes the tool but does not authorize its writes. When the user has authorized automatic scoped implementation and its tool actions, use supported task-scoped permissions for only the declared files and commands. Keep the ordinary permission mode and persistent settings. Do not accept unrelated prompts or override managed denials. Verify the installed client's matching syntax. Current Claude file-write rules use `Edit(path)`, including for Write, with `//` for an absolute filesystem path. `Write(path)` is not an equivalent path rule. Verify the actual tool result and permission-denial fields, not only process exit0. [Permission matching](https://code.claude.com/docs/en/permissions#read-and-edit)

Use the supported approval path. On a rejection, record the actual action and stated reason. Determine whether it denies the external destination/Claude route, the underlying operation, or both. Do not infer a destination-only rejection from a generic denial. Never retry by rewording, splitting, changing wrappers, permissions, accounts or hosts to pass review. An applicable new user grant or materially new primary evidence can enter the supported review path. It does not guarantee acceptance.

If the rejection is limited to external transmission or Claude launch, and the same scoped local work is independently authorized and permitted, transfer it automatically to native Codex. Omit the denied external transmission. Use normal local tool approvals. For small work use Sol6.1 at the applicable effort or Extra High by default. For complex work verify Astra6.1 Medium and its exact host identifier. This is a route failure, not proof of quota exhaustion. If the required target is unavailable, retain the packet and report that limit. Do not silently substitute another model or change the planning chat.

Before any transfer, verify that no Claude process started or that the owned writer and its tools have stopped. Preserve the exact packet, edits, tests, consumed budget, attempt history and current holds. A pending evaluation or prohibited local operation keeps execution blocked. A denial of the underlying operation applies to every route. When scope or cessation is unknown, retain the blocker and request only the missing decision. Do not resume a second writer after the original route recovers.

If a supported startup defect prevents transfer before task receipt, use the same bounded route assessment. Retain whether the prompt was attempted and whether its receipt was observed. Unknown delivery never permits replay. A browser or terminal defect does not grant new authority. Stop at existing retry/evaluation limits. The fallback does not reset them.

Report requested route, actual route, failure class and verification limits. Ask for Claude destination permission only when that route is required or selected and actual permission is missing. Continue separately permitted local work without waiting for that optional destination decision. Log repeated failures through Helm's repair-ticket loop. Do not report an approval rejection as a model, quota or subscription failure.

## Preserve prompt-delivery time

Use [bounded startup](bounded-startup.md) for a prepared, task-owned host driver and verified terminal transitions. Finish preparation before the timed launch only when the governing protocol permits it. Keep session-bound trust and subscription-route verification before the first model request. Cost status and remaining quota are optional. Preserve the original clocks, caps, closed attempts, and one pending user question. Verify actual task receipt before recording implementation as started.

## Keep a small receipt and one owner

Store safe states in the existing task-owned run record, not a second status system:

- CLI version, check time and execution context; safe auth route and override-presence result.
- Actual workspace, trust/permission state and the one pending user question, if any.
- Included-usage/credit-continuation evidence or the precise unknown.
- Requested versus observed model/effort, whether a request started, and the verified Remote Control URL or null.
- Process ownership, current phase, checkpoint and next action.

Before retrying, reconcile that receipt with the exact live process; a missing handle follows monitoring's [lost-handle recovery](monitoring.md#recover-a-lost-session-handle). Keep one implementation owner and preserve the task packet if blocked. A closed preflight session is not a running worker. Continue authorized writing/research or other independent preparation within its own scope; do not use a worker failure to silently reclassify assigned implementation as native work.
