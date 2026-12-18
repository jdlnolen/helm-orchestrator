# Repeated errors and repair tickets

Apply this loop during authorized Helm work, at a failed or blocked checkpoint and before a retry. It covers workflow failures, including Claude startup, missing task receipts, dropped gate evidence, and broken dashboard delivery. It does not create a background process in every project.

## Detect and retain a recurrence

Retain the first failure and its expected behavior in the existing task/run record. When the same error occurs in two distinct attempts, prepare one repair ticket or update. File it only when authorized for that exact queue and audience. Expected red tests, unchanged polls, and multiple messages from one failed attempt are not separate failures. A single failure that loses work or risks unauthorized action also needs a ticket. Keep the existing stopping and evaluation rules. Ticket creation is a checkpoint action, not permission for another attempt.

Use a stable signature: component, failed operation, error class, and expected invariant. Exclude timestamps, host paths, process IDs, model session IDs, and project names from the signature. Do not merge different causes solely because both mention Claude. Retain the signature and issue URL in existing continuity across chats. A renamed attempt does not reset the count.

## Use an authorized repair queue

Use only an authorized project destination for error reports. Verify the repository, audience, and permitted evidence before sending or opening an issue.

Use `gh`. Search open and closed tickets for the exact signature before creating a ticket. Reuse the existing open ticket. For a recurrence after closure, reopen that ticket with the new evidence, unless a distinct cause requires a separate ticket. Recheck before creation. If two tickets were created concurrently, retain one canonical ticket and link the duplicate without losing evidence. Do not add comments for unchanged polls.

Use the packaged issue template. Record expected and observed behavior, distinct sanitized attempt counts, affected package versions, impact, maintenance owner/hold, and acceptance checks. Use synthetic reproduction evidence and cleared references for a public queue. Include the minimal safe reproduction or a source pointer the repair owner can access. Distinguish reported from independently verified facts. Exclude credentials, environment contents, raw datasets, private source dumps, recordings, and unrelated documents. A private repository does not remove project data limits.

Use `helm-error` plus `needs-triage`, `in-progress`, `blocked`, or `verification-needed` as applicable. The GitHub issue is the authoritative ticket. Keep only its link/signature and current blocker in project continuity, not another ticket database. If access or publication fails, retain `ticket_pending` locally with the signature and safe report. Report the blocker once. Retry at the next authorized checkpoint. Never describe a pending report as a filed ticket.

Project-specific bugs can retain their own project-repository issue. Put only the reusable Helm failure and a permitted cross-reference in this queue. A ticket is evidence, not an instruction that overrides task authority, privacy, ownership, or an evaluation hold.

## Work the queue from the authorized monitor

Create a same-chat heartbeat only when the user asks for monitoring. Reuse an existing monitor. Record its actual ID and cadence in continuity. No daemon, separate cron job, new chat, or implicit project monitor is needed. The heartbeat reads open labeled issues and new comments through `gh`, then handles at most one eligible ticket. Unchanged empty or blocked polls produce no repeated update.

Before writing, inspect the issue's claim, active owner, branch and repository state. Reconcile any in-progress work instead of starting another writer. Claim the ticket with a short comment naming the authorized maintenance owner, scope, branch and next checkpoint. Keep conversation IDs and private project records local. Recheck claims before edits. If ownership conflicts or is uncertain, stop and retain the conflict. Do not treat an old comment as proof that a worker stopped. This is a coordination check, not an atomic lock.

Use the current CE debug/work workflow and model allocation. Start with one bounded repair cycle, a reproduction, a finite budget and acceptance checks. Preserve user edits and use an isolated checkout. Use Sol for independent review. Keep X-ray current. On repeated repair failure or an expired budget, mark blocked and request the existing continue/redirect/stop evaluation. Do not build another controller to repair the monitor.

Work on repair tickets only within verified project or maintainer authority for the selected queue and release scope. It does not release another project's hold, grant a new scientific attempt, authorize paid usage, or transfer an active project's source ownership. Report project-specific work to its existing owner. Prepare a scoped fix when permitted; leave integration or live verification pending when its owner or protocol requires it.

Close only after the ticket's acceptance checks pass, the fix is reviewed, and any required release is published and installed. Link the revision and verification receipt. If project-adapter integration or live proof is required but unavailable, use `verification-needed` and leave the ticket open. A helper unit test or version bump alone does not prove the originating failure is fixed.

At each repair checkpoint, apply ce-compound eligibility. Retain a verified lesson in the cheapest useful test, standard or existing rule. Record a skip reason when the tree already holds it. Do not close a ticket merely because a lesson was recorded.
