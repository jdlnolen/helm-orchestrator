# Check the complete batch before dispatch

Apply this contract to multi-provider qualification, comparison and capacity batches. It does not start a research task or clear a hold.

## Freeze the batch inputs

Before the first provider call, collect current observations for **every planned call of every entrant**. Give each role and call a stable unique ID. Do not collapse two role profiles into one family entry. Use the exact child profile for each planned call. Include nested deadlines, tool limits, permissions, native autoload settings and prompt composition in its canonical profile digest. Include the full request, selected skill bytes, shared documents and protocol inputs. A parent profile is insufficient.

Read each client's effective configuration and actual skill discovery. Retain the complete discovered path inventory and all explicitly disabled paths, including missing files. Record the exact file digest or `null` for an absent file. Bind disabled status to retained host evidence of the effective disabled configuration and its source precedence. A name match, user config alone, or a caller assertion without that evidence does not prove isolation. Cloud and bundled discovery settings remain part of the runtime record.

The host prepares the `helm.qualification-preflight.v1` snapshot for the bundled [validator](../../../scripts/qualification_preflight.py). It contains:

- `inputs`: nonempty named SHA-256 digests for all shared frozen inputs.
- `entrants`: every planned call ID from the frozen roster, each with `profile_sha256`, `request_sha256`, `runtime_sha256`, and `skills`.
- `skills`: exact discovered and explicitly disabled paths. Each entry has `sha256`, Boolean `enabled`, and `disable_evidence_sha256`.

Compare snapshot call IDs with the frozen call roster before accepting either snapshot. The schema cannot prove discovery completeness. Use 64 lowercase hex digits for digests. Disabled entries require the evidence digest, even when the file is absent. Enabled entries require a file digest and `disable_evidence_sha256: null`. Runtime evidence binds the host, client version, discovery roots and effective configuration. Keep evidence files at their existing authorized local destination. Do not put secrets or source contents in a snapshot.

## Compare before any call

Compare the **approved frozen snapshot**, not a newly accepted baseline, with the complete current batch snapshot. Use [a trusted host Python](../../helm/SKILL.md#check-before-each-invocation):

```bash
"<absolute-python>" -I -B "<verified-helm-root>/scripts/qualification_preflight.py" expected.json observed.json
```

Exit 0 means these snapshots match. It grants no task, spend, model, tool or dispatch authority. Exit 1 blocks dispatch. Save the result under a new, immutable attempt record. Retain both snapshots and their digests. Do not overwrite a prior record or print raw private evidence into a public ticket.

If one entrant fails, send no request to any entrant. Report `preflight_failed` separately from a provider outcome. Before each later call, recheck the whole batch and all applicable live gates. This reduces avoidable partial batches. It is not an atomic environment lock. Drift after an observation can still occur.

Do not discard a changed skill because it is disabled. Classify disabled-file drift separately, but keep exact equality as the default. Unknown state, new paths, missing evidence and changed prompt-bearing inputs remain blocked. A change to this policy needs an explicit, reviewable owner decision before the first call. Preserve the old snapshot, precise changed paths, evidence, approval and replacement snapshot. A restored file does not restore task authority or extend a clock.

## Keep provider attempts separate

The validator performs no provider operation and has no attempt counter. The host retains its existing ledger. Record a dispatch attempt before a possibly delivered send. Keep successful, failed, aborted and uncertain sends distinct. A preflight failure adds no provider call. It does not prove that a different process made no calls. After a partial batch, preserve all consumed calls and remaining budgets. Never reset the ledger, replay a request or refresh the baseline automatically.

Test the actual host integration with synthetic inputs before admission. Include later-entrant drift before the first call, disabled-file change/removal, changed requests and nested limits, unknown disable evidence, and mid-batch drift. A passing validator test does not establish project integration, native disable enforcement or live transport. Existing project protocols require explicit migration. Keep those gaps visible.

## Exercise the host checker offline

Before dispatch, test the actual request extraction and output checker with invented fixtures. Bind the checker source and fixture result into the frozen host evidence. A matching batch snapshot alone does not prove that a decoder was called correctly. Recheck this evidence when the request format, decoder, checker or role criteria change.

Use the exact framed request boundary that the worker receives. Select the intended request field under its real schema. Reject a missing, repeated, malformed or ambiguous boundary. Follow declared byte lengths when the framing uses them. Reject duplicate packet members; do not accept a parser's last-value-wins result. Do not search for the first JSON object, a date-like string or an arbitrary basket in surrounding prose. Validate the packet schema before reading its fields. Retain the request digest and the extracted values and types at the approved private destination.

Read the actual decoder signature and input contract. Convert the selected packet cutoff to its required calendar-date type at the host boundary; reject a datetime or an invalid date when the contract requires a date. Supply the packet's explicit basket and all other required context. Never omit an argument because the decoder has a default. For example, a decoder with `decode_action(raw, *, as_of, basket=...)` requires a verified typed `as_of` and an explicit `basket=packet_basket`. Do not hard-code a project basket in Helm.

Before a live call, exercise the complete extraction-to-decoder path. Use a valid invented action with a basket different from the decoder default, plus invalid fixtures for wrong cutoff, missing or extra symbols, malformed JSON and fenced trader JSON. Check the exact expected rejection for each case. A blanket exception handler or an always-failing checker cannot pass this check. Also test missing and duplicate frame boundaries, a decoy object outside the frame and invalid packet fields. Keep these tests offline and bound them under the existing task limits.

Keep one output contract for each role. A trader's strict JSON must pass unchanged through its exact decoder. Do not remove fences, rewrite dates, replace symbols, normalize weights or repair a retained answer. Isolation-only evidence uses its declared isolation criteria, not the trader action decoder or a generic JSON gate. A fenced isolation report is neither automatically accepted nor automatically rejected. Check its required content, native request binding, tools and execution evidence under the approved protocol. Isolation acceptance cannot establish trader validity or release a dependent role. Unknown role criteria remain blocked.

For a host-check failure after a response, preserve the original response and attempt record. Fix and review the host checker offline. Replay the same retained bytes through it with zero provider calls, and record the raw-response digest, request digest, checker revision, decoder inputs, outcome and evidence limits. Do not replay inference, edit the answer or renew an allowance. If captures are unavailable, state that retained replay is unverified. Keep dependent work held until its exact prerequisite passes.

Apply [offline test and clock checks](offline-host-checks.md) to any selected test continuation. A shared rule or passing invented fixture does not prove that an existing project helper has migrated. Verify that integration separately before use; preserve every owner evaluation and hold.
