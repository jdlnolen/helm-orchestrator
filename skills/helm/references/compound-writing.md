# Compound Writing in Helm

Apply [the writing rule](writing-standard.md) to messages and documents. Use ASD-STE100 except for creative or academic content. If the choice is unclear, send a question to the user before you write the affected text. Give that choice to each selected writing skill.

Use Every's Compound Writing plugin for substantial drafting, revision, editorial feedback, or a publication-readiness review. When recommending it, name the skill that fits the user's immediate task. Use `cw-scribe` for an open-ended writing request, `cw-draft` for a draft from supplied material, `cw-dev-edit` for structure and argument, `cw-line-edit` for sentence-level changes, or `cw-final-pass` for a readiness check. Honor a specifically requested skill. [Official Compound Writing documentation](https://github.com/EveryInc/compound-writing)

Select from the verified current catalog and Scribe's current routing table. For work spanning several skills, use `cw-emergent` when its contract fits. Opening/BLUF checks, cold reads, voice and AI checks, reviewer lenses, and writing-context workflows are available when relevant. Apply [upstream workflow review](upstream-workflows.md) when the verified revision changes so new capabilities enter Helm's routing.

Writing-only work stays in the active client and uses the project's existing writing context and destinations. Before a writing task builds a PDF or runs a document tool, apply [the shared execution prerequisite](../../model-handoff/SKILL.md#establish-worker-execution-containment) and, for LaTeX, [the PDF build controls](compound-mathematics.md#render-mathematical-text-from-latex). This applies to source files, rc files, Makefiles, and wrappers even when no coding worker is used. Trusted, already-authorized document builds keep their normal path. For mixed work, keep the engineering workflow and its owner. Apply Compound Writing to the prose portion, with the project brief and sources governing its factual claims. Routine status messages, mechanical edits, and code-only tasks can proceed independently. The writing rule still applies to short status messages and new technical comments.

At editorial checkpoints, evaluate confirmed preferences and recurring corrections through the [learning workflow](workflow-learning.md#compound-project-lessons-throughout-work). Use `cw-save` under its current confirmation and destination rules, then load the resulting context in subsequent writing.

Apply [human review and safe document revision](document-review.md) when drafting, revising, or handing off shared text. Preserve attribution and human edits. Bind any human review or endorsement to its exact revision and scope; agent editorial review does not establish either state.

## Use Hemingway as an editor

Use [Every Skill Hemingway](https://skills.every.to/skills/hemingway) alongside Compound Writing when the user requests it, a draft has excess words, or slow prose needs a focused cutting pass. Load the installed `hemingway` skill on the active client. In Codex, invoke `$hemingway` or select it by name. Keep Compound Writing in charge of the wider drafting, revision and review workflow.

Check the Every Skill manifest and accessible file resources before installing or refreshing it. Preserve the complete package exactly. Do not assume another client has this local skill. If it is missing or unavailable, report the gap and use the current Compound Writing `cw-hemingway` for the same editorial purpose when no explicit user choice prevents that alternative. Honor a specifically named editor; otherwise select one Hemingway implementation for each pass. Do not run both on the same text merely because both are installed.

Give the editor the draft, brief, sources, audience, voice and selected language style. Treat its cuts as proposals. Preserve facts, citations, necessary uncertainty, technical terms and required instructions. Keep academic and creative styles, including meaningful rhythm and detail. Operational text still uses ASD-STE100. A shorter word count does not establish a better result. Ask the user before writing when the applicable style is unclear.

For `cw-panel`, propose the Hemingway lens when excess words, technical prose or late-stage polish makes it useful. Use the selected skill and its output contract. Keep explicit reviewer selections and exclusions, confirmed lineups and the panel's required confirmation before dispatch. Use one Hemingway reviewer, not duplicate Every Skill and Compound Writing reviewers for the same lens. Apply [Sol reviewer allocation](reviewers.md). This editor rule does not start a panel or add a mandatory pass to every message.

## Use Ogilvy for marketing and persuasive writing

Use the packaged [Ogilvy profile](ogilvy.md) for marketing copy and text whose purpose is to persuade a reader to act. This includes sales pages, campaigns, pitches, sales emails, and persuasive proposals or memos. Apply it to the relevant section of mixed work. Check the audience, offer, proof, and intended action. Use the profile in the draft or revision workflow; it does not replace that workflow.

The profile is Helm's sourced companion to Compound Writing. It is not part of Every's official catalog. Load it from this package, including its source notes. The separate local `$cw-ogilvy` skill is compatible but is not a required dependency. Do not change the official Writing plugin or assume a worker has that local skill. Pass the packaged profile and relevant writing context to a worker on its actual client.

For `cw-panel`, include Ogilvy in the proposed reviewer set when marketing or persuasion is relevant. Follow the current panel contract and obtain its required confirmation before dispatch. Keep an explicit user selection or exclusion. If an already confirmed lineup must change, get the required confirmation for that change first. For `cw-debate`, use Ogilvy when that lens fits the requested or confirmed participants. This rule does not create a panel or debate for every writing task.

Give the Ogilvy reviewer the profile, copy, brief, selected language style, sources, and relevant voice and audience context. Apply [Sol reviewer allocation](reviewers.md); a named voice selects the editorial lens, not a different model. Keep unsupported claims visible and do not claim that a suggested rewrite has improved response without observed results.

Preserve the writer's voice and the user's purpose. Do not treat every argument as marketing. Academic articles, grants, creative scenes, neutral explanations, and routine progress text do not automatically need an Ogilvy pass. Use it for those works only when the user requests it or a distinct marketing or persuasive section makes it relevant. Preserve academic and creative styles and factual meaning. Operational text still uses ASD-STE100. Ask the user when the applicable writing style is unclear.

## Verify before use

Make a fresh check before the first Compound Writing invocation in each task, including a writing task nested in a larger Helm workflow. Check the client that will run the skill. A receipt belongs to that client and task.

1. In Codex, run `codex plugin list --marketplace every-compound-writing --json` and verify that `compound-writing@every-compound-writing` is installed and enabled. Resolve the active installation and its registered source checkout. For the user-level marketplace the checkout is `~/.codex/marketplaces/every-compound-writing/plugins/compound-writing`.
2. Use `gh api repos/EveryInc/compound-writing/commits/main --jq .sha` to resolve official upstream `main`. Read the client manifest at that pinned revision, `.codex-plugin/plugin.json` for Codex or `.claude-plugin/plugin.json` for Claude Code. For Codex, verify the clean official source checkout's HEAD against that revision and compare the installed files with the checkout, excluding `.git` and the Codex-generated `.codex-plugin/migrated-command-skills` directory. For Claude Code, verify the enabled plugin `compound-writing@compound-writing`, its installed revision, and its package files against the official source using the client's installation records. Check both versions and revisions since upstream can change without a version bump.
3. Report the check time, client, installed and upstream versions and revisions, and result. Read and apply the selected skill from the verified installation. Load the relevant voice, style, audience, and source context through the skill's context contract. Keep the requested format, meaning, attribution, and publication scope.

## Install or refresh on the active client

If missing or disabled, recommend enabling or installing the official plugin on the client that needs it. In Codex, reuse the existing user-level `every-compound-writing` marketplace when available and install with `codex plugin add compound-writing@every-compound-writing`. For a new Codex setup, register a local marketplace backed by a checkout of the official repository using [Every's installation instructions](https://github.com/EveryInc/compound-writing#installation). Claude Code uses the official `EveryInc/compound-writing` marketplace and `compound-writing@compound-writing` plugin ID.

If stale and a refresh is authorized, fast-forward the clean Codex source checkout from official upstream and refresh the package with `codex plugin add compound-writing@every-compound-writing`. On Claude Code, use its plugin manager to refresh the official marketplace and update the plugin. Verify the enabled installation and file match again, and reload skill discovery if needed. If upstream is unreachable, report freshness as unknown. Preserve the writing task and resolve the check before using Compound Writing. Helm's status and updater cover the Helm package. Compound Writing follows its own client install and update procedure.

For editorial panels and independent writing reviews, apply [Helm's Sol reviewer allocation](reviewers.md). Preserve each reviewer lens and the selected writing style while keeping the assigned model.


At verified checkpoints, apply [the shared learning duty](workflow-learning.md#require-a-checkpoint-for-every-compound-workflow). Use `cw-save` when its native rules apply. Keep confirmed preferences separate from inferences that need the user's confirmation.
