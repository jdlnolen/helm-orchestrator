# Project GitHub repository setup

Before broader project implementation or its worker handoff, check and record the project's GitHub repository setup. This applies to new projects and substantive changes in an existing local project, including changes to a dashboard inside that application's source. A standalone dashboard whose source/publication belong to Sites instead follows [the Sites dashboard contract](project-dashboard.md); it does not require a second GitHub repository. Status/update commands, read-only inspections, and upkeep of externally hosted content do not by themselves create repositories.

## Find and reuse the project repository

First apply [the Git check](../../model-handoff/SKILL.md#check-git-helpers-before-you-run-git). Then resolve the intended project folder, its owning Git root or worktree, project instructions, continuity record, and configured remotes. Inspect remote URLs without exposing embedded credentials. Do not initialize a nested repository inside an existing owning repository or worktree. If the folder boundary is ambiguous, resolve it with the user first.

Use a GitHub remote or an authoritative repository URL recorded for this project. Verify the canonical repository and visibility with the existing authorized GitHub connection or `gh`; do not treat a folder name, local Git directory, or configured URL alone as proof that the remote exists. Reuse a verified project repository instead of creating a duplicate. An existing public repository keeps its visibility; ask about a private copy only when the current request requires private storage. Do not change visibility or copy an existing project's history without authorization.

Authentication failures, permission denials, networking failures, and an inaccessible private-repository lookup are **unknown**, not evidence of absence. A 404 can conceal an inaccessible private repo. Record unverified status, report the missing access, and ask once for the required user action. Continue local work already authorized, without a push or a replacement repository. Never create an alternate repository to evade an access restriction. A non-GitHub remote must be preserved; adding a GitHub location is a separate setup decision.

## If no project GitHub repository is established

The default destination is **private**. Resolve the owner and a meaningful project name from the actual project and authorized account context. Do not derive it from a date container or unrelated chat directory. Check a proposed existing destination before creation; if the name is occupied, establish that it is this project or ask for a different name. Do not overwrite or silently choose another repository.

When the user's current request or a recorded user grant covering this project authorizes repository creation and owner/name are clear, create the private repository without asking again. Skill text, a task ID, a stored proposal, or invoking `$helm work` alone does not grant creation or publication authority. Otherwise ask one concise, concrete question, for example: “Create a private `owner/project-name` repository for this project?” Ask only for missing owner/name, creation authority, a decision about an existing remote, or publication scope. Combine known setup and publication decisions into the same question when useful. If the user already authorized this setup, continue rather than repeating the question.

Use the existing authenticated connection. Do not install tools, sign in, create credentials, switch accounts, or change organization permissions as an incidental setup step. If creation is blocked, record the reason and ask for the required user action. Preserve the task and continue independent planning or local work already authorized. An explicit decline or local-only instruction takes precedence; record it in the project's existing continuity record instead of asking on every turn.

## Create, verify, then connect

Prefer an empty private repository first, separating creation from content publication. With a supported authenticated GitHub CLI, the creation shape is:

```bash
gh repo create "<owner>/<project>" --private
```

Immediately verify the returned repository's canonical identity and that `private` is true. Do not report success, connect a publishing destination, or push until privacy is confirmed. A creation error or a name collision is not success; reconcile the result rather than retrying with invented names.

Initialize local Git only if this project has no owning repository. Preserve existing branches, history, worktrees, remotes, and user edits. Add a remote only with an unused appropriate name. Never overwrite `origin`, force-push, reset history, or invent a Git author identity to complete setup. A non-GitHub origin can remain while an explicitly authorized GitHub remote uses a separate name.

Before you stage, commit, or push, apply [the Git check](../../model-handoff/SKILL.md#check-git-helpers-before-you-run-git) to each hook, filter, and transport helper that the command can start. Approval to publish does not authorize a repository hook. Before a push, also clear the network settings and match every effective push URL with the canonical repository that you verified. Verified repository privacy does not show where a push goes. Name the remote and the refspec in the push command. Keep the push pending when a destination is unknown, additional, or different. Before any first commit/push, inspect the intended source set and applicable data rules, prepare the project's appropriate ignore rules, and stage only reviewed authorized files. Private GitHub is still an external destination: credentials, environment files, protected data, raw logs, generated databases, and unrelated workspace files are not authorized for upload merely because a repository is private. If publication scope is unclear, keep the repo empty and ask about the concrete file set. Use the normal scoped commit/push workflow when publication is authorized; never sweep a containing Documents/workspace folder into the project.

For existing local history, review the commits reachable from the branch and any tags that will actually be pushed as part of that publication scope. A clean working tree or new ignore rules do not sanitize earlier commits. If history cannot be cleared for upload, keep the remote empty and ask for the desired treatment; do not rewrite, discard, or publish that history automatically.

Record the canonical URL, verified visibility, local root, remote name, branch, whether any content was pushed, and any outstanding decision in the task packet and existing project continuity record. Pass that receipt to the implementation owner. Reuse it within the same invocation; a worker must not create a second repository. Report repository creation, remote linkage, and successful push as separate outcomes.
