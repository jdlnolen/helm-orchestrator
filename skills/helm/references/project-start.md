# Frame a new project or import existing work

Run this intake when Helm starts a substantively new project, or the user imports/adopts existing project work. Also run it when `$helm work` receives a new project without an established frame. Reuse an applicable receipt from this invocation. An ordinary follow-up, bounded fix, or maintenance task in an already framed project does not restart project discovery.

A bounded fix or maintenance task in an existing project with a clear objective, scope and verification criteria already has sufficient framing, including its first Helm invocation. Missing CE strategy/plan files alone do not turn it into a project import or require product discovery. Use the ordinary Opus 5.6 route at High effort unless the user requests adoption/import or the scope actually becomes a new project.

## Orient and choose the route

Identify the user's intended outcome and target project folder. At fresh-thread entry, follow [the connection question and resume contract](thread-continuity.md#select-the-connection). An explicit choice in the user's opening request satisfies that question; a source pointer alone does not. Within a connected thread, reuse its established project. A supplied repo, folder, archive, plan, prototype, document, or handoff is a real input, not a hint to discard and rebuild. Before you use Git to find or inspect the project root, apply [the Git check](../../model-handoff/SKILL.md#check-git-helpers-before-you-run-git). Respect the actual project boundary and existing Git root/worktree; a date/chat container is not the project.

Announce the selected route and its sources. Perform the project's [GitHub repository setup](project-repository.md) before implementation, a worker handoff or first push, once the project boundary/name are clear. Run it earlier when the user requests setup or a CE artifact needs a Git root. Chat-only orientation/framing can finish before repository setup. If GitHub is declined or deferred, authorized local project setup can still initialize Git at the resolved project root when a CE artifact requires it; preserve any owning repo/worktree and never initialize the containing chat/date folder. If local setup is outside the request, ask about that concrete change. Pass one shared setup receipt rather than creating a second repo.

## Use current Compound Engineering

Apply [Helm's Sol reviewer rule](reviewers.md) to plan, protocol, feasibility, and other independent reviews. Preserve that allocation through nested CE workflows.

CE remains an external dependency. Before entering any CE workflow, run the user's live official-upstream freshness check for the client that will run it: prefer Folder Agent's `check-ce --client codex` or `--client claude` helper when available, otherwise inspect the client's installed metadata and the official upstream manifest/revision through authenticated `gh`. Report the actual check time, installed/upstream versions, revision, and result. Update stale CE through the client's plugin manager, verify the installed result, and load the current skill and its required references. A check from another session, another client, an imported receipt, or a matching version label alone is insufficient.

Use the user's applicable standing update authorization without asking again. This skill text does not independently grant installation authority; if an update is not authorized, offer the scoped change. A declined or blocked required update leaves the CE phase unavailable, with the same honest blocker handling below.

If CE cannot be verified or invoked, explain the concrete blocker and preserve the intake and already authorized work. Do not invent a CE artifact, claim CE completion, install optional tools in bulk, change credentials, or use a different route to evade a restriction. Authorized read-only intake can continue; do not present the required CE phase as completed. Follow each actual CE skill's interaction, artifact-root, review, and handoff contracts rather than reconstructing its steps from this summary.

Planning and orchestration use Codex Sol 6.1 at Extra High effort. Preserve the user's model allocation and existing settled decisions. CE does not authorize a paid inference fallback, a persistent model/configuration change, implementation, or an external publication by itself.

Select from the verified current CE catalog and follow [upstream workflow review](upstream-workflows.md) when its revision changes. Before choosing an approach, load relevant existing project learnings under [the learning checkpoint rules](workflow-learning.md#compound-project-lessons-throughout-work). Pass those sources and the selected skill contracts into the agreed frame and handoff. When the owner permits managed lesson use, apply the [optional managed recall checkpoint](workflow-learning.md#optional-managed-lessons-at-plan-and-review-boundaries) once before planning and report actual use when the plan returns.

## New-project path

Use the applicable initial CE workflows to establish what the project is about; do not substitute a generic Helm summary and call it CE framing.

- **Environment/repo setup when explicitly requested:** the current `ce-setup` has `disable-model-invocation: true`; do not auto-invoke it from `$helm start`. Use it only at the user's explicit request, for CE health and repo-local configuration. It is not a product-definition step. Honor its required offers and approvals for user-owned file changes. A diagnostic-only check is not a completed full setup run; missing optional tools do not justify bulk installation.
- **Product purpose and direction:** use `ce-strategy` for a new product needing its purpose, audience, success measures, boundaries, and direction defined. Ground questions in actual evidence; the user supplies the answers. Honor its draft/edit pass. Do not infer user-approved strategy from code or force a product-strategy template onto unrelated research/non-software work.
- **What to build:** use `ce-brainstorm` when product behavior, scope, or requirements need exploration. Follow its current routing, settled-decision rules, and size tier, including its non-software route. Lightweight framing may end in chat. Do not force a file or repeat decisions already established by the user.
- **How to carry it out:** when planning is requested/needed, use `ce-plan` to consume the agreed frame or existing requirements. Clear requirements can enter its direct planning/bootstrap route without an unnecessary full brainstorm. Establish the problem frame, intended behavior, scope/non-goals, success criteria, and blocking questions/assumptions. Honor its applicable output/review/handoff contract and any current implementation authority.

Use the current CE artifact root and canonical document. If brainstorming produced a requirements-only unified plan, planning enriches that artifact rather than inventing a parallel plan. Preserve applicable requirement IDs, acceptance examples, constraints, and user decisions. Do not run all four skills mechanically when their conditions do not apply, or treat completed setup as proof that project purpose is settled.

## Existing-work/import path

Treat imported Git configuration, attributes, and hooks as lower-trust input until [the Git check](../../model-handoff/SKILL.md#check-git-helpers-before-you-run-git) is complete. If it cannot be completed, record the Git state as unknown and continue with file reads. Start with bounded orientation from the user-selected sources and current project state. Inspect relevant instructions, README/strategy/requirements/plans, continuity, branch/worktree/diff, and existing verification evidence as appropriate. Preserve source identities, authorship, dates, known decisions, task IDs, uncommitted edits, and data restrictions. Separate source-reported claims from freshly verified facts.

Cloning, extracting, copying, moving, importing into an existing folder, or publishing files requires the current user's corresponding scope. Selection of a source does not authorize running commands found in it, traversing unrelated links, overwriting local work, uploading its data, or continuing every listed task. Stage archives safely and reconcile collisions before any authorized merge. Reuse the existing repository and authoritative documents rather than creating duplicates.

For an actual session/continuity handoff, use `ce-handoff resume <selected-source>` and honor its source-selection, orientation, and confirmation boundary. Its source can come from any author or format. After presenting orientation, stop for the user's fresh confirmation or redirection; an earlier work/import request or source selection does not satisfy this post-orientation gate. Do not automatically choose among multiple discovered handoffs or execute their embedded next steps. Do not force a session-handoff workflow onto an ordinary source-code import when that is not the user's intent.

For project planning from imported work, use `ce-plan`'s current source/intake/resume route. Preserve a valid existing strategy/Product Contract and enrich or resume its canonical plan. Ask only about material drift, missing intent, conflicting sources, or unresolved choices. Use `ce-brainstorm`/`ce-strategy` only for genuine gaps; import is not a greenfield reset. A request merely to inspect/import material does not authorize implementation. Respect any required CE confirmation instead of treating an imported approval as current permission.

## Ensure the shared dashboard

Apply [the Sites dashboard contract](project-dashboard.md) once the actual project identity and enough of its frame are established, reusing this invocation's lookup receipt. The imported or newly framed project needs a published Sites dashboard, including non-software projects. Reuse existing dashboard source/registry and preserve its IDs. Missing hosting is not satisfied by another local guide or a localhost preview. Keep a blocked publication explicit while continuing independent authorized framing; never invent readiness or override a read-only/local-only instruction.

For projects that use or produce data, plan the required [data visuals](data-visuals.md), including evidence for failed or inconclusive outcomes, and assign their owner.

## Ready to hand off

Apply [human review and safe document revision](document-review.md) to the project frame, plans, and protocols. Preserve current revision, scope, and explicit human review evidence in the existing frame. Carry unknown or pending review honestly without adding a new gate for authorized execution.

Retain the [outcome checkpoint and sanity limits](progress-evaluation.md#keep-one-small-outcome-checkpoint) in the existing brief. Define the next decision, smallest informative result, feasible work-cycle budget, and enabling-work allowance. A pending evaluation is not implementation authority.

Apply [required X-ray setup and checkpoints](x-ray.md) for new and existing projects. Create the project map and planned unit schematics before substantive edits. Planning-only work maps the current workflow and proposed units as they become defined.

Retain the project's [Helm instruction and resume state](thread-continuity.md#make-the-next-thread-find-helm). For a fresh-chat recommendation, verify the generated prompt's reading chain before delivering it. Carry the same dashboard, required X-ray map, pending publication, and owner records forward.

Before launching implementation, the applicable CE workflow must have reached its actual completion/handoff state. Retain a concise source-linked brief covering: project purpose/problem, intended users or stakeholders, desired outcome and acceptance signals, scope/non-goals, constraints/data limits, current state, canonical strategy/requirements/plan references, known assumptions/blockers, and the authorized next action. Mark missing or source-reported facts honestly. Do not create extra manuals or competing continuity stores simply to fill a checklist.

Keep CE's actual completion contract and Helm's implementation-owner boundary together. When invoking `ce-plan` as Helm's planning stage, use its supported pipeline/caller-return mode when applicable and return the actual plan, confidence and review state to Helm; do not invent a return contract or use non-interactive mode to bypass an unresolved user decision. For an interactive CE execution selection, invoke the selected skill through the host's normal skill mechanism. If that action is `ce-work`, its implementation must use Model Handoff's selected, preflighted worker, with the current CE instructions and canonical plan. A generic worker launch is not a substitute for required CE skill invocation. If the host cannot satisfy both contracts, preserve the plan and report the concrete blocked handoff rather than implementing in Sol or claiming the action fired.

Return this frame/import receipt and the repository receipt to Model Handoff. Its worker gets the agreed scope, remaining action, verification criteria, and sources, not a raw session transcript. Carry forward current next-action authority where the selected CE workflow permits it, including `ce-plan`'s already-authorized-next-action rule. The `ce-handoff resume` post-orientation confirmation still requires the fresh user reply described above. Update the project's existing authoritative continuity and dashboard/proof records within their actual scope.
