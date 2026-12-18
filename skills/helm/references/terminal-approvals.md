# Reduce terminal approval noise

Read this when terminal input or repeated approval prompts interrupt a Helm task. First distinguish waiting for output from sending new input. A tool named `write_stdin` may perform both; its name does not establish which operation needs approval or why. Inspect the current tool schema and the actual approval result before diagnosing the gate.

## Wait without sending input

For finite commands, use the execution tool's supported completion wait. In a client that retains a running orchestration cell, await the command in that cell and resume it through the cell's wait tool. A cell ID and a terminal session ID are different handles: use each only with the tool that returned it. Respect the client's documented wait limits and keep the user informed.

For a long Claude worker, prefer the task-owned durable session and read-only pane/status inspection in [monitoring](../../model-handoff/references/monitoring.md). Choose that supervision path before launch when it fits the host. It avoids using terminal input merely to collect output. It does not authorize relaying a pending permission answer, replacing a denied input call with keystrokes, or moving an existing restricted operation into another runner.

When actual input is necessary, send only the bounded payload required by the observed prompt. Let its completion wait return the output before adding empty polls. Preserve any integration's credential-handling requirements: a required secret stdin exchange must stay on that supported channel. Do not move credentials into command arguments, shell history, files or logs to avoid an input approval. Obtain short-lived credentials near the exchange when the integration supports it; approval delays can still expire them.

## Keep launcher source out of interactive input

Prepare a task-owned launcher file outside the interactive terminal. Start it with a bounded command that names that file. Do not feed shell or Python source through stdin at any layer that shares the interactive child's terminal. A heredoc can become terminal input even when the child reports a TTY. A TTY check alone does not prove an empty prompt or safe input routing. See [bounded startup](../../model-handoff/references/bounded-startup.md#prepare-before-the-timed-launch).

Before a slash command or other planned input, capture the current task-owned terminal. Verify the complete input buffer, including multiline text and restored drafts. One blank visible line is insufficient. Also verify the expected session identity and state. An empty buffer is necessary for a control command. It does not prove that no earlier inference occurred.

Cancellation can restore earlier multiline input. Do not assume that Ctrl-U clears the full buffer. After cancellation or editing, observe the resulting complete buffer again. If any text remains or the state is uncertain, send no planned control and no Enter. Preserve the failure and use supported cleanup for only the exact owned session. Do not start another session or reset its limits without applicable task authority.

Record unintended and uncertain prompt submissions separately from planned calls. Retain their original counts and overhead. Do not relabel the session as a zero-call diagnostic. Verify the exact owned process/session exit through the existing supervision contract. A successful local input call or an exit report from another session is insufficient.

Helm does not require a usage or cost-status query before an authorized task. This input rule applies when a terminal control is already needed and authorized. It does not add a subscription check or authorize a diagnostic model turn.

## Use supported approval controls

Shell prefix rules match command arguments. Do not assume an allow rule for the launch command also grants later terminal input, or invent a `write_stdin` prefix rule when the client exposes no such setting. Record an unknown approval cause as unknown. An empty read-only poll and input that can execute code deserve different assessment.

If the user asks for automatic approval, check the current client's documented controls and the active chat mode. Codex supports **Approve for me** for eligible requests; it keeps the sandbox and sends requests to automatic review. Current local Codex configuration calls the reviewer `auto_review`, used with an eligible policy such as `on-request`. Local configuration is not proof of an active chat's mode and cannot override managed requirements. Consult the [current automatic-review documentation](https://learn.chatgpt.com/docs/sandboxing/auto-review) before advising or changing settings; availability and names can change. Automatic review can deny requests and adds model usage. Do not promise every stdin call will pass.

Prefer the chat's supported permission selector when the user wants that mode for the current task. If it is user-controlled or unavailable through tools, give the exact selection and state that it has not been changed. Do not rewrite global defaults, replace the review policy or disable sandboxing to solve one noisy tool. Keep required trust, cost and tool gates from [Helm's authority rule](../SKILL.md#reuse-authority-within-its-layer). A review denial follows that rule; switching input channels or permission modes to get past it is not a remedy.
