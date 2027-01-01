# Use Sol for reviewers

At the start of an authorized review boundary, the task supervisor applies [optional managed lesson recall](workflow-learning.md#optional-managed-lessons-at-plan-and-review-boundaries) if enabled for the project. Keep one boundary UUID and one report of actual citations across the review. Give reviewers only the authorized applicable subset; leave the review and its required gates intact when recall is unavailable. The supervisor reports use after the review returns.

After the complete development cycle, and immediately before production delivery or publication to a public repository, apply [the Claude Security release review](security-sweep.md). Ordinary reviews, including external reviews, do not start a security scan. Claude Security is the sole required security scanner and reviews the exact candidate through its official workflow. This exception to the Sol reviewer default sets no fixed scanner model. Sol supervises, assesses the result and applicable hooks, and gives final approval. Sol and ordinary reviews do not replace the security scanner.

The suggested Helm reviewer allocation is Sol, subject to the installing user’s model instructions. Apply this to code, plans, protocols, documents, evidence, and completion reviews. It includes independent reviewers, native subagents, and review phases inside Compound Engineering or Compound Writing.

Use the verified Sol 6.1 identifier, `gpt-6.1-sol`, at Extra High (`xhigh`) by default. A later explicit task- or reviewer-specific model or effort instruction takes precedence within its scope. Preserve an active task's user-selected lower-effort override, including its reviewers when that override governs the task. Keep the current planning chat's settings. An effort change does not authorize a different model family.

Pass this allocation into every delegated task that can request review. Select reviewers explicitly when the host supports model controls. A persona or specialist lens changes the review question, not the model allocation. Use separate contexts and evidence for independent review. Do not select Terra or a different model family to obtain diversity.

Before dispatch, apply [native review evidence checks](security-sweep.md#check-native-codex-review-evidence) when using Codex. Resolve the exact model and supported effort on the authorized host. After dispatch, retain the requested and observed model, effort, scope, and source checkpoint in existing review evidence. A launch flag alone does not prove the model served. Mark unavailable identity or effort evidence as unknown.

If Sol 6.1 or its required controls are unavailable, preserve the review packet and report the blocker. Do not silently substitute another release, model, or provider. If an upstream workflow requires an incompatible reviewer route, retain that gate and report the conflict. Existing data, authorization, subscription, and one-writer rules remain in force.

An explicit user request for Fable, Astra, or another named reviewer is a review-only override. It does not select an implementation fallback, release data, or widen task authority.

This rule assigns review work. Fable retains complex implementation, Opus 5.6 retains small repairs at High effort, and Astra retains its confirmed Fable-quota fallback condition under [Model Handoff](../../model-handoff/SKILL.md#allocate-the-work).

## Show independent reviews side by side

When the task already calls for multiple independent reviews, give each reviewer the same brief and pinned evidence revision. Keep their answers separate until each reviewer finishes. In the existing review record, put each recommendation, its evidence, and unresolved findings in adjacent rows or columns before the synthesis. Record an unavailable review as pending. Preserve meaningful differences and identify any decision that needs the owner. Use the existing reviewer allocation and the number of reviews the task requires.
