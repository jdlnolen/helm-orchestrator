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
        elif (finding.get('disposition') not in ('resolved', 'accepted')
              or not isinstance(finding.get('rationale'), str) or not finding['rationale'].strip()):
            problems.append(f'{role}: unresolved {finding["severity"]} finding')
    return problems


def plugin_errors(plugins, snapshot, target, scope, claude_actions, used_receipts):
    if not isinstance(plugins, dict) or set(plugins) != {'daybreak', 'security_guidance'}:
        return ['Daybreak and Security Guidance evidence required']
    problems = []
    receipts = list(used_receipts)
    for role, provider in [('daybreak', 'defense-factory@openai-curated-remote'), ('security_guidance', 'security-guidance@claude-plugins-official')]:
        entry = plugins[role]
        if (not isinstance(entry, dict) or entry.get('provider') != provider
                or entry.get('snapshot') != snapshot or not isinstance(entry.get('receipt'), str)
                or not entry['receipt'].strip() or entry['receipt'] != entry['receipt'].strip()):
            problems.append(f'{role}: missing or stale verified evidence')
            continue
        receipts.append(entry['receipt'].casefold())
        status = entry.get('status')
        if role == 'daybreak':
            if (status != 'completed' or entry.get('target') != target or entry.get('scope') != scope
                    or not isinstance(entry.get('version'), str) or not entry['version'].strip()):
                problems.append('daybreak: completed scan of exact candidate and scope required')
        else:
            if (not isinstance(entry.get('revision'), str) or not re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', entry['revision'])
                    or entry.get('preflight_verified') is not True or entry.get('actions') != claude_actions):
                problems.append('security_guidance: verified preflight and action history required')
            if status != ('completed' if claude_actions else 'not_applicable'):
                problems.append('security_guidance: verified applicable hook evidence required')
            hooks = entry.get('hooks')
            if not isinstance(hooks, dict) or set(hooks) != set(claude_actions):
                problems.append('security_guidance: missing applicable hook reports')
            elif any(not isinstance(hook, dict) or hook.get('status') != 'completed'
                     or hook.get('snapshot') != snapshot or hook.get('revision') != entry.get('revision')
                     or hook.get('covers_all_actions') is not True
                     or not isinstance(hook.get('receipt'), str) or not hook['receipt'].strip() or hook['receipt'] != hook['receipt'].strip()
                     for hook in hooks.values()):
                problems.append('security_guidance: incomplete hook report')
            else:
                receipts.extend(hook['receipt'].casefold() for hook in hooks.values())
        problems.extend(finding_errors(role, entry.get('findings')))
    if 'edit' in claude_actions and 'stop' not in claude_actions:
        problems.append('security_guidance: edited candidate requires completed Stop review')
    if len(set(receipts)) != len(receipts):
        problems.append('distinct provider evidence receipts required')
    return problems


def errors(record, expected_snapshot, target, scope, claude_actions):
    if not isinstance(record, dict):
        return ['invalid receipt']
    snapshot = record.get('snapshot')
    if not isinstance(snapshot, str) or not re.fullmatch(r'[0-9a-f]{64}', snapshot):
        return ['invalid snapshot digest']
    if snapshot != expected_snapshot:
        return ['stale snapshot digest']
    reviews = record.get('reviews')
    if not isinstance(reviews, list) or len(reviews) != 2 or not all(isinstance(review, dict) for review in reviews):
        return ['two independent reviews required']
    if {review.get('role') for review in reviews if isinstance(review.get('role'), str)} != {'astra', 'fable'}:
        return ['Astra and Fable reviews required']
    problems = []
    receipts = []
    for review in reviews:
        role = review['role']
        model = review.get('model')
        pattern = r'gpt-[0-9]+(?:\.[0-9]+)*-astra' if role == 'astra' else r'claude-fable-5-2'
        if not isinstance(model, str) or not re.fullmatch(pattern, model) or review.get("requested_model") != model:
            problems.append(f'{role}: served model mismatch')
        receipt = review.get('receipt')
        if not isinstance(receipt, str) or not receipt.strip() or receipt != receipt.strip():
            problems.append(f'{role}: missing verified receipt')
        else:
            receipts.append(receipt.casefold())
        if review.get('requested_effort') != 'medium' or not review.get('observed_effort'):
            problems.append(f'{role}: missing effort evidence')
        if review.get('snapshot') != snapshot or review.get('complete') is not True:
            problems.append(f'{role}: incomplete or stale review')
        problems.extend(finding_errors(role, review.get('findings')))
    if len(set(receipts)) != 2:
        problems.append('distinct review receipts required')
    sol = record.get('sol')
    if (not isinstance(sol, dict) or sol.get('verified') is not True or sol.get('snapshot') != snapshot
            or sol.get('model') != 'gpt-6.1-sol' or sol.get('requested_model') != sol.get('model')
            or not isinstance(sol.get('receipt'), str) or not sol['receipt'].strip()
            or sol['receipt'].casefold() in receipts):
        problems.append('Sol verification required')
    if not isinstance(target, str) or not re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', target) or not isinstance(scope, str) or not scope.strip() or scope != scope.strip():
        problems.append('independently pinned scan target and scope required')
    if isinstance(sol, dict) and isinstance(sol.get('receipt'), str):
        receipts.append(sol['receipt'].strip().casefold())
    problems.extend(plugin_errors(record.get('plugins'), snapshot, target, scope, claude_actions, receipts))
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
    parser.add_argument('--claude-actions', required=True,  help='Actions from verified native Claude history')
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
