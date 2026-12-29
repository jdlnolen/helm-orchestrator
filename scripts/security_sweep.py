#!/usr/bin/env python3
"""Check the consistency of host-verified security sweep receipts."""
import argparse
import hashlib
import json
import re
from pathlib import Path


def errors(record, expected_snapshot):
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
        findings = review.get('findings')
        if not isinstance(findings, list):
            problems.append(f'{role}: missing findings')
            continue
        for finding in findings:
            if not isinstance(finding, dict) or finding.get('severity') not in ('critical', 'high', 'medium', 'low', 'info'):
                problems.append(f'{role}: invalid finding')
                continue
            if finding['severity'] in ('critical', 'high'):
                problems.append(f'{role}: blocking {finding["severity"]} finding on current snapshot')
                continue
            if finding.get('disposition') not in ('resolved', 'accepted') or not finding.get('rationale'):
                problems.append(f'{role}: unresolved {finding["severity"]} finding')
    if len(set(receipts)) != 2:
        problems.append('distinct review receipts required')
    sol = record.get('sol')
    if (not isinstance(sol, dict) or sol.get('verified') is not True or sol.get('snapshot') != snapshot
            or sol.get('model') != 'gpt-6.1-sol' or sol.get('requested_model') != sol.get('model')
            or not isinstance(sol.get('receipt'), str) or not sol['receipt'].strip()
            or sol['receipt'].casefold() in receipts):
        problems.append('Sol verification required')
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
    parser.add_argument('--snapshot', help='Optional additional expected SHA-256')
    args = parser.parse_args()
    try:
        snapshot = hashlib.sha256(args.packet.read_bytes()).hexdigest()
        problems = errors(json.loads(args.receipt.read_text(encoding='utf-8'), object_pairs_hook=unique_object), snapshot)
        if args.snapshot is not None and snapshot != args.snapshot:
            problems.append('packet digest mismatch')
    except (OSError, ValueError, RecursionError):
        problems = ['unreadable receipt']
    print(json.dumps({'consistent': not problems, 'errors': problems, 'authentication': 'host verification required'}))
    return int(bool(problems))


if __name__ == '__main__':
    raise SystemExit(main())
