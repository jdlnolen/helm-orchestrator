#!/usr/bin/env python3
"""Check the consistency of host-verified security sweep receipts."""
import sys

if __name__ == "__main__" and not sys.flags.isolated:
    raise SystemExit("Run the security receipt checker with python3 -I -B.")

import argparse
import hashlib
import json
import re
from pathlib import Path

SCHEMA = 2
PROVIDER_SERVICES = {
    'openai': ('daybreak',),
    'anthropic': ('claude-security-plugin', 'claude-security-repo-scanner'),
}
GUIDANCE_PROVIDER = 'security-guidance@claude-plugins-official'
COMPLETION_KIND = 'daybreak-native-completion'
COMPLETION_FIELDS = {'kind', 'native_status', 'finding_count', 'source_coverage', 'limitations'}


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def identifier(value):
    return nonblank(value) and value == value.strip()


def finding_errors(role, findings):
    if not isinstance(findings, list):
        return [f'{role}: missing findings']
    problems = []
    for finding in findings:
        if not isinstance(finding, dict) or finding.get('severity') not in ('critical', 'high', 'medium', 'low', 'info'):
            problems.append(f'{role}: invalid finding')
            continue
        if finding['severity'] in ('critical', 'high'):
            problems.append(f'{role}: blocking {finding["severity"]} finding on current snapshot')
        elif finding.get('disposition') not in ('resolved', 'accepted') or not nonblank(finding.get('rationale')):
            problems.append(f'{role}: unresolved {finding["severity"]} finding')
    return problems


def coverage_complete(coverage):
    if (not isinstance(coverage, dict) or coverage.get('complete') is not True
            or not nonblank(coverage.get('summary'))):
        return False
    limitations = coverage.get('limitations')
    return isinstance(limitations, list) and all(nonblank(item) for item in limitations)


def completion_errors(review):
    """Check Daybreak completion evidence, which leaves file-level source coverage unknown."""
    role = review['role']
    if 'coverage' in review:
        return [f'{role}: use coverage or completion_evidence, not both']
    if role != 'openai' or review.get('provider') != role or review.get('service') != 'daybreak':
        return [f'{role}: native completion evidence is valid only for OpenAI Daybreak']
    evidence = review['completion_evidence']
    if not isinstance(evidence, dict) or set(evidence) != COMPLETION_FIELDS:
        return [f'{role}: invalid native completion evidence']
    problems = []
    limitations = evidence['limitations']
    if (evidence['kind'] != COMPLETION_KIND or evidence['native_status'] != 'completed'
            or evidence['source_coverage'] != 'unknown' or not isinstance(limitations, list)
            or not limitations or not all(nonblank(item) for item in limitations)):
        problems.append(f'{role}: invalid native completion evidence')
    count, findings = evidence['finding_count'], review.get('findings')
    # An exact int type rejects booleans. A list length cannot match a negative count.
    if type(count) is not int or not isinstance(findings, list) or count != len(findings):
        problems.append(f'{role}: finding_count must equal the number of findings')
    elif not all(isinstance(finding, dict) and nonblank(finding.get('detail_reference')) for finding in findings):
        problems.append(f'{role}: finding detail reference required')
    return problems


def review_errors(review, snapshot, target, scope):
    role = review['role']
    problems = []
    if review.get('provider') != role:
        problems.append(f'{role}: provider mismatch')
    if review.get('service') not in PROVIDER_SERVICES[role]:
        problems.append(f'{role}: unsupported security service')
    if review.get('status') != 'completed' or review.get('complete') is not True:
        problems.append(f'{role}: incomplete review')
    if review.get('snapshot') != snapshot:
        problems.append(f'{role}: stale review')
    if review.get('target') != target or review.get('scope') != scope:
        problems.append(f'{role}: review of exact candidate and scope required')
    for field in ('version', 'run_id', 'receipt'):
        if not identifier(review.get(field)):
            problems.append(f'{role}: missing verified {field}')
    for field in ('requested_model', 'model', 'requested_effort', 'observed_effort'):
        if not nonblank(review.get(field)):
            problems.append(f'{role}: missing {field}; record unknown when unavailable')
    if 'completion_evidence' in review:
        problems.extend(completion_errors(review))
    elif not coverage_complete(review.get('coverage')):
        problems.append(f'{role}: complete verified coverage required')
    problems.extend(finding_errors(role, review.get('findings')))
    return problems


def sol_errors(sol, snapshot, reviews):
    if (not isinstance(sol, dict) or sol.get('verified') is not True or sol.get('snapshot') != snapshot
            or sol.get('model') != 'gpt-6.1-sol' or sol.get('requested_model') != sol.get('model')
            or not identifier(sol.get('receipt'))):
        return ['Sol verification required']
    problems = []
    if sol.get('approved') is not True:
        problems.append('Sol approval required')
    reconciled = sol.get('reconciled_review_receipts')
    current = [review['receipt'] for review in reviews if identifier(review.get('receipt'))]
    if (not isinstance(reconciled, list) or len(reconciled) != 2
            or not all(isinstance(item, str) for item in reconciled) or sorted(reconciled) != sorted(current)):
        problems.append('Sol reconciliation of both current reviews required')
    return problems


def guidance_errors(plugins, snapshot, claude_actions):
    """Return the problems and the receipts for the additional native hook evidence."""
    if not isinstance(plugins, dict) or set(plugins) != {'security_guidance'}:
        return ['Security Guidance evidence required'], []
    problems = []
    if 'edit' in claude_actions and 'stop' not in claude_actions:
        problems.append('security_guidance: edited candidate requires completed Stop review')
    entry = plugins['security_guidance']
    if (not isinstance(entry, dict) or entry.get('provider') != GUIDANCE_PROVIDER
            or entry.get('snapshot') != snapshot or not identifier(entry.get('receipt'))):
        problems.append('security_guidance: missing or stale verified evidence')
        return problems, []
    receipts = [entry['receipt']]
    if (not isinstance(entry.get('revision'), str) or not re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', entry['revision'])
            or entry.get('preflight_verified') is not True or entry.get('actions') != claude_actions):
        problems.append('security_guidance: verified preflight and action history required')
    if entry.get('status') != ('completed' if claude_actions else 'not_applicable'):
        problems.append('security_guidance: verified applicable hook evidence required')
    hooks = entry.get('hooks')
    if not isinstance(hooks, dict) or set(hooks) != set(claude_actions):
        problems.append('security_guidance: missing applicable hook reports')
    elif any(not isinstance(hook, dict) or hook.get('status') != 'completed'
             or hook.get('snapshot') != snapshot or hook.get('revision') != entry.get('revision')
             or hook.get('covers_all_actions') is not True or not identifier(hook.get('receipt'))
             for hook in hooks.values()):
        problems.append('security_guidance: incomplete hook report')
    else:
        receipts.extend(hook['receipt'] for hook in hooks.values())
    problems.extend(finding_errors('security_guidance', entry.get('findings')))
    return problems, receipts


def errors(record, expected_snapshot, target, scope, claude_actions):
    if not isinstance(record, dict):
        return ['invalid receipt']
    if type(record.get('schema')) is not int or record['schema'] != SCHEMA:
        return ['receipt schema 2 required']
    snapshot = record.get('snapshot')
    if not isinstance(snapshot, str) or not re.fullmatch(r'[0-9a-f]{64}', snapshot):
        return ['invalid snapshot digest']
    if snapshot != expected_snapshot:
        return ['stale snapshot digest']
    reviews = record.get('reviews')
    if not isinstance(reviews, list) or len(reviews) != 2 or not all(isinstance(review, dict) for review in reviews):
        return ['two independent provider reviews required']
    if {review.get('role') for review in reviews if isinstance(review.get('role'), str)} != set(PROVIDER_SERVICES):
        return ['one OpenAI and one Anthropic review required']
    problems = []
    if (not isinstance(target, str) or not re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', target)
            or not identifier(scope)):
        problems.append('independently pinned scan target and scope required')
    for review in reviews:
        problems.extend(review_errors(review, snapshot, target, scope))
    sol = record.get('sol')
    problems.extend(sol_errors(sol, snapshot, reviews))
    hook_problems, hook_receipts = guidance_errors(record.get('plugins'), snapshot, claude_actions)
    problems.extend(hook_problems)
    # One review may use its run ID as its receipt. Separate evidence records may not share either value.
    evidence = [{review[field].casefold() for field in ('run_id', 'receipt') if identifier(review.get(field))}
                for review in reviews]
    if isinstance(sol, dict) and identifier(sol.get('receipt')):
        evidence.append({sol['receipt'].casefold()})
    evidence.extend({receipt.casefold()} for receipt in hook_receipts)
    if sum(len(values) for values in evidence) != len(set().union(*evidence)):
        problems.append('distinct run and receipt evidence required')
    return problems


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate receipt key")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('receipt', type=Path)
    parser.add_argument('--packet', required=True, type=Path, help='Independently verified current review packet')
    parser.add_argument('--snapshot', required=True, help='Independently verified packet SHA-256')
    parser.add_argument('--target', required=True, help='Independently verified immutable candidate commit or tree SHA')
    parser.add_argument('--scope', required=True, help='Independently verified scan scope descriptor')
    parser.add_argument('--claude-actions', required=True, help='Actions from verified native Claude history')
    args = parser.parse_args()
    try:
        snapshot = hashlib.sha256(args.packet.read_bytes()).hexdigest()
        actions = [] if args.claude_actions == 'none' else args.claude_actions.split(',')
        if len(set(actions)) != len(actions) or set(actions) - {'edit', 'stop', 'commit', 'push'}:
            raise ValueError('invalid Claude actions')
        problems = errors(json.loads(args.receipt.read_text(encoding='utf-8'), object_pairs_hook=unique_object), snapshot, args.target, args.scope, actions)
        if args.snapshot is not None and snapshot != args.snapshot:
            problems.append('packet digest mismatch')
    except (OSError, ValueError, RecursionError):
        problems = ['unreadable receipt']
    print(json.dumps({'consistent': not problems, 'errors': problems, 'authentication': 'host verification required'}))
    return int(bool(problems))


if __name__ == '__main__':
    raise SystemExit(main())
