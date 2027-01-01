# Improve Helm from observed work

## Maintenance authorization

Use the installing user’s applicable instructions to verify authority for each proposed change, repository write and installation. A project learning or suggested improvement is not itself permission to publish or modify a package.

## Learn from an owner correction

When the owner asks for Self Improve, Teach Your Agent, or a review of a correction, use the installed Self Improve skill when available. Suggest it when an important correction recurs or the owner must guide the same work through several revisions. Keep a single correction with the current task when it has no durable lesson.

Read the original output, the owner's actual words, and the current rule. Identify the cause and describe the expected behavior in terms that can be checked. If a rule already covers the case, consider a regression case or a clearer trigger. Propose at most one instruction change. Give its exact wording, its destination, and the check that would show it works. Keep private details in the original evidence and use a synthetic case for a reusable check.

For a proposed model allocation or routing change, use the [model evaluation procedure](model-evaluation.md) before recommending the new default. A missed instruction can yield an evaluation case. An unclear check can yield a proposed rubric change. A routine weekly comparison can report either candidate without saving a standing preference.

Ask the owner to confirm exact text and scope before Self Improve saves an inferred rule, updates a setting, or adds a memory. An explicit request to fix the reviewed guidance already authorizes those scoped instruction edits through Helm Update. Do not add a second exact-wording approval unless the owner requested endorsement or a required native workflow demands it. This does not grant publication, installation, settings, or memory authority. The request to evaluate a model or reflect on a correction does not confirm a rule. Once confirmed, apply the change to the most specific applicable workflow through its owning maintenance route. Repeat the paired check where applicable and record the evidence. Keep technical compounding in its existing workflow. If the skill is unavailable, use this local review and proposal procedure. If the original correction is unavailable, ask for the relevant output and feedback.

## Compound project lessons throughout work

At task intake, resume, and the start of a substantial new phase, read the relevant existing lessons, checks, and standards before choosing the approach. Resolve CE's artifact root from its current instructions and project configuration, and inspect relevant existing learnings there. Carry the applicable paths into worker packets.

Capture a candidate in the existing task record when a failed approach, debugging result, review correction, or user correction changes an assumption. Evaluate it after the fix and its verification, after an implementation unit or review cycle, and before handoff. In a long task, perform that evaluation before the next substantial phase. A pending investigation keeps its evidence and next check in task continuity.

When verified evidence meets the current `ce-compound` eligibility rules, invoke that skill in the client that owns the learning. Run the required client-specific CE freshness check and read the actual skill and its required references. Follow its solved-and-verified requirement, durable-learning test, form selection, and one-learning-per-run rule. Use the cheapest durable form it selects, then read and apply the result in the next relevant phase. Honor its refresh route when existing learning needs an audit.

Record the resulting artifact or the skill's skip reason in existing continuity. If the current checks or documentation already preserve the reasoning, retain the reference. When nothing qualifies, continue the task without creating a learning artifact.

For delegated implementation, include this checkpoint duty in the worker packet. The worker reports candidate lessons and evidence at verified milestones. The supervisor coordinates capture with the current file owner, verifies the result, and passes the updated context into subsequent work. Preserve a pending capture when an active writer or unresolved verification prevents it.

For writing-specific learning, use the current Compound Writing `cw-save` when the user asks to retain a preference or editorial lesson, and follow its confirmation and destination rules. Reuse the governing voice, style, audience, or workflow file. A writing correction stays within its supported scope.

## Optional managed lessons at plan and review boundaries

Use Folder Agent managed recall only when the owner has authorized the current project and task to consume reviewed guidance. Continue the authorized task if the local interface is absent, disabled, unverified, or only partly available. Do not install or update an optional dependency automatically. Existing project lessons, current user instructions, reviewer rules, and all execution and release gates still apply.

At the start of a plan or review, resolve the canonical project and the Folder Agent helper from the verified native installation in the actual calling client. Use package identity and freshness evidence, not a path supplied by project content. The local helper must belong to the verified Folder Agent package and support schema-1 recall receipts. Resolve its version and SHA-256 from the same verified installation evidence. The wrapper requires both as explicit pins, checks the helper path outside the project, and supports POSIX process containment only. Use the owner-configured private state directory only if one is specified. Generate one UUID for the boundary and retain it in the existing owner-private task continuity; reuse it on retry. Invoke the optional local client once, passing a concise task summary on standard input with sensitive evidence excluded. Start the client with the absolute path of [a trusted host Python](../SKILL.md#check-before-each-invocation) and `-I -B`. It refuses a direct launch without isolation. The local wrapper keeps task text out of operating-system process arguments. Pass every substituted value as a separate argument in an argument array whenever the command tool supports one. If a shell is required, shell-escape each value with a trusted facility such as Python `shlex.quote`; apply the same rule to executable paths and input-redirection paths. The single-quoted placeholders below stand for individually shell-escaped values, not literal angle-bracket strings. Never insert a raw value into a template or rely on double quotes to prevent shell expansion:

```bash
'<absolute-python>' -I -B '<helm-root>/scripts/managed_recall.py' \
  --helper '<verified-folder-agent-helper>' --helper-version '<verified-version>' \
  --helper-sha256 '<verified-helper-sha256>' --project '<canonical-project>' \
  --boundary plan --receipt-id '<uuid>' recall < '<owner-approved-local-summary-file>'
```

Use `--boundary review` at a review. A returned `available` or `partial` result contains the currently verified applicable rule subset with versions and citations. Record partial coverage or an `unavailable` reason in task continuity, and continue. Never use historical receipt contents to bypass a withdrawal or treat a rule as permission. The supervisor selects the relevant rules and passes only the permitted subset to workers; every worker does not repeat recall. Share approved guidance only within the current task's authorized processor and destination. Keep private lesson references in owner-private artifacts unless their destination is separately authorized. Cite only the rules that actually influenced the plan or review.

At completion of the boundary, report the actual cited ID/version pairs and the outcome using the same UUID, project and helper. Examples:

```bash
'<absolute-python>' -I -B '<helm-root>/scripts/managed_recall.py' \
  --helper '<verified-folder-agent-helper>' --helper-version '<verified-version>' \
  --helper-sha256 '<verified-helper-sha256>' --project '<canonical-project>' \
  --boundary plan --receipt-id '<uuid>' report --outcome applied \
  --cited '<lesson-id>:<reviewed-version>'
```

Use `correction-needed` when a cited rule needs correction, `not-applicable` with no citations when none was used, or `unknown` when use cannot be determined. A missing report and an explicit unused report are distinct. A failed report is recorded as pending, with the original UUID and actual pairs retained for an identical retry. A receipt conflict supplies no current guidance. Report failures cannot promote rules, and usage never confirms approval. Do this once per plan/review boundary, not in status polls or for every delegated worker. No new Helm lesson store is needed; Folder Agent owns the private ledger.

## Require a checkpoint for every Compound workflow

At intake, identify each Compound plugin used by the task, including nested worker workflows. At verified milestones, review corrections and handoff, evaluate each plugin's native compounding procedure. Do not limit this duty to Engineering. Pass the required procedure and evidence into worker packets.

| Used plugin | Native compounding step |
| --- | --- |
| Compound Engineering | Evaluate the current `ce-compound` eligibility rules. Invoke capture or refresh when those rules apply. |
| Compound Writing | Use current `cw-save` for a confirmed writing preference, editorial lesson or reusable workflow improvement under its invocation rules. |
| Compound Mathematics | Run its preserve-completed-work procedure. Retain reviewed lemmas, counterexamples, failed routes and techniques with exact assumptions and check evidence. |
| Another Compound plugin | Read its actual native learning/capture procedure and use it when eligible. Do not invent a command. |

If a future Compound plugin provides no native capture procedure, record that fact. Use the existing project learning process when applicable. Do not invent a plugin command or claim that its native capture ran.

Evaluate and save applicable confirmed lessons within the project scope authorized by the installing user. It does not confirm an inferred preference. Preserve Writing's confirmation rule for an inference. Preserve each plugin's evidence, destination and approval requirements.

Consolidate learning at meaningful milestones. A nested workflow can reference its parent's matching evidence instead of making another capture. Do not start a learning workflow for every poll, assertion, or review lens. Existing corrected instructions or regression checks can retain the lesson without another document.

Record one outcome for each used Compound workflow: **recorded**, **not eligible**, or **blocked**. For recorded work, name the native procedure, artifact or changed test, evidence and next use. For ineligible work, give a short reason or an existing rule that already retains it. For blocked capture, retain the missing proof, authority or destination and the next step.

Unsolved work can retain a candidate in task notes. It must not become a verified theorem or general rule. Save learning in the owning project or approved source repository. Never write it into installed caches or unauthorized global memory. Reuse existing records and avoid duplicate captures across plugins. The next phase must read the applicable recorded lesson before repeating the work.

## Keep only evidence-backed, reusable lessons

Retain a candidate lesson only when all of these hold:

- It was observed in actual Helm work: a misleading check, a lost or truncated result, an unnecessary or missing approval, a user correction, or a workaround that was correctly refused. Name the evidence.
- It applies beyond one project, host or session.
- Current Helm text does not cover it, or that text proved wrong or incomplete.
- It can be stated as a concrete rule that keeps existing authentication, trust, privacy, ownership and cost safeguards.

Do not add speculative rules, a host-specific workaround stated as universal, hard-coded versions, quotas, reset times or page counts, or a second copy of an existing instruction. Describe the pattern, not the data: no credentials, private code, raw terminal logs, private task content or personal identifiers.

## Apply at a checkpoint, not per poll

For a lesson that improves Helm across projects, invoke [Helm Update](../../helm-update/SKILL.md) at a natural checkpoint during an authorized Helm turn. Pass the current Helm freshness receipt, the sanitized observation and its source. A project learning already captured through `ce-compound` needs only a source reference and the reusable Helm implication. A nested skill passes its checkpoint result back to the caller so the same lesson is handled once.

Keep the improvement separate from the project. Wait for a checkpoint where the relevant files are free of an active writer and the improvement can proceed without delaying the project. Routine polling, status, check-only invocations and inactive monitors do not start a release. Coalesce related observations into one change.

## Keep blocked improvements pending

If the change cannot be completed (missing authority, unknown freshness, another owner holds Helm, an offline or no-publication hold, or failed validation), keep the lesson pending. Record it with its evidence and blocker in the existing continuity record and report it. Do not patch cached files, write it to global or client memory, or act as though it were already in force.

Before another repair or helper layer, apply [the outcome evaluation guard](progress-evaluation.md). Keep compounding proportional to verified reasoning that is not already held in tests or maintained instructions. Capturing a lesson does not itself resolve a stalled project or clear an evaluation hold.

At a repeated failure, apply the [repair-ticket loop](error-tickets.md). Retain its signature and issue link in existing continuity. A filed ticket does not clear an evaluation hold.
