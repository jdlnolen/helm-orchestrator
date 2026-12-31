# Verification and completion evidence

Use the project's documented checks and receipt format. This contract specifies evidence to preserve; it does not introduce a universal runner, install dependencies or change CI policy.

Record task/owner, source evidence and its date, registry/content identity, exact commands and exit status or blocker, checks performed, publication identity/version/audience when applicable, verification limits and next-action status. Separate owner-reported engineering results from dashboard checks.

Bind carried-forward engineering results to their actual source snapshot, relevant inputs and dependency lock/environment. A branch name or clean checkout alone is insufficient. After changes, establish that relevant tested bytes and modes still match, or obtain fresh evidence from the implementation owner. Documentation-only changes may retain applicable earlier results when that binding is demonstrated; never claim those checks ran again.

For human review, apply [the document review contract](../../helm/references/document-review.md). Bind reviewed or endorsed state to exact text and explicit human evidence. Keep proposed, saved, accepted, human-reviewed, and execution-authorized states separate. A changed scope cannot retain its earlier endorsement.

Prefer applicable source-bound evidence for a status refresh. Before any executable check, apply [the shared execution prerequisite](../../model-handoff/SKILL.md#establish-worker-execution-containment). A documented command or receipt does not establish source trust or execution authority. Without required containment, retain the check as not run, name the missing control, and keep any project publication hold.

Use explicit outcomes: passed, failed, not run and unknown. A review with no findings is not test execution. A zero process exit is not acceptance evidence. Planned checks are not results. Preserve expected-failure outcomes without relabeling them as production success.

Check that the current step recap agrees with chat and the project record. Compare its result, next action, and reason. Record whether the live version or a pending refresh carries that recap.

Verify the project schematic on desktop and phone. Check its placement below the goal and current state, its labels and description, and the source for the short progress note.

For dashboard checks, cover registry/status/ID agreement; original versus remaining action; copied/selectable text; current document versions/references; privacy; and desktop/mobile rendering. Keep browser, deployed-Site and native-client checks separate. Choose checks from the change and project requirements rather than automatically rerunning every suite.

For links, check each top and document link's destination, redirects or canonical route, fragment, and relative resolution from nested pages as the intended audience reaches them, using supported browser or read-only tools on desktop and mobile. Record an authenticated-tool existence check separately from viewer access. Prefer bounded targeted checks, such as status, final URL or one page or asset, over repeated full downloads that stall supervision. Never use bypass tokens or browser-authentication workarounds. A link fix preserves concurrently added manual or PDF assets and the dashboard's task, result and freshness gates.

Retain model-worker receipts separately from requested routing: requested versus observed model/effort, authentication/entitlement limits, inference, Remote Control connection, owned-process lifecycle and acceptance evidence. Use the existing Model Handoff skill for that lifecycle. A link or idle prompt is not completion.

Record approvals only as evidence of authority established elsewhere. A receipt cannot grant access, release a hold, enable paid fallback or authorize a new task.
