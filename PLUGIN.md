# Helm installation and maintenance

Plugin: `helm@jdlnolen-helm-public`. Canonical repository: `jdlnolen/helm-orchestrator`. Version: 0.2.6.

The [onboarding guide](README.md) ships with the package and is available from `$helm help`. All active skills check freshness before work within the user’s network authority. A no-network request uses local evidence and reports live freshness as unverified. The check is per invocation, not an idle background service. The supported package manager installs releases when the user requests an update or when an authorized Helm Update workflow has verified its published change. Every identified project also checks for a cloud-hosted Sites dashboard and creates/publishes one when missing when the installing user has authorized the destination, audience and payload; explicitly read-only/local-only requests and pure plugin diagnostics retain their limits. Reuse its stable Site ID and deployed URL across Codex apps. `$helm health --check-only` is diagnostic only and does not create or publish a dashboard.

## Migration

Install and verify Helm using the selected marketplace. If another Helm edition or standalone Model Handoff skill conflicts, use the client plugin manager to choose one after obtaining the user’s approval. Preserve unrelated plugins and model settings.

## Publish a change

1. Use the maintenance project's required X-ray map and scoped schematic before source edits. Reconcile the verified result and release receipt at handoff. Bump both plugin manifests together when publishing package changes.
2. Review the [onboarding guide](README.md) against the release diff. Update the workflow diagram, command examples, capabilities, and setup or troubleshooting steps wherever behavior changed. Replace the top release note with `> **New in VERSION**. What changed for users.` using the manifest version. For a maintenance release, say what changed and whether users need to do anything. Record the guide review and reproducible release checks in the owning maintenance project.
   When a release integrates upstream workflow changes, reconcile the [reviewed dependency revisions](skills/helm/references/upstream-workflows.md#reviewed-upstream-baseline) and record which changed contracts were adopted or deferred and why.
3. Run the meaningful tests and validate all active skills. Regenerate `release.json` with `python3 -I -B scripts/build_release.py` and run it again with `--check` before committing. Both commands require a nonempty guide release note for the manifest version. The inventory includes the guide and excludes itself and ignored runtime/VCS files.
4. Complete all earlier steps and the ordinary independent review, and then freeze the candidate. Immediately before publication, apply the [mandatory code security sweep](skills/helm/references/security-sweep.md) to code, execution-controlling configuration, infrastructure, script, dependency, and operative agent-instruction changes. Run the security receipt validator against the current pinned packet before publication and include the release inventory in the packet. A native completed Daybreak scan with no findings needs no pasted report. A shipping change needs a complete new candidate and both scans again. The same sweep covers installation of the unchanged candidate. With maintainer authority, push the checked snapshot to main and verify the remote commit. After installation, confirm that the enabled package, including its guide, matches the pinned upstream inventory.

The active package and its generated release inventory are the distributable source. Keep any owner-specific archival and validation records outside the repository.
