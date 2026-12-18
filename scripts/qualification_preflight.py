#!/usr/bin/env python3
"""Compare complete host snapshots without dispatch, baseline refresh or settings writes.

The host owns discovery, disable evidence, canonical hashes, deadlines and the
attempt ledger. This validator cannot attest a host, prevent a race, or undo a
provider call. Use it before the first call and again before each dispatch.
"""
import argparse
import copy
import json
import re
from pathlib import Path

SCHEMA = 'helm.qualification-preflight.v1'
DIGEST = re.compile(r'[0-9a-f]{64}')


def _digest(value):
    return isinstance(value, str) and DIGEST.fullmatch(value) is not None


def _mapping(value, nonempty=False):
    return (isinstance(value, dict) and (bool(value) or not nonempty)
            and all(isinstance(k, str) and k for k in value))


def _valid(snapshot):
    if not _mapping(snapshot) or set(snapshot) != {'schema', 'inputs', 'entrants'}:
        return False
    if snapshot['schema'] != SCHEMA or not _mapping(snapshot['inputs'], True):
        return False
    if not all(_digest(x) for x in snapshot['inputs'].values()):
        return False
    if not _mapping(snapshot['entrants'], True):
        return False
    for entrant in snapshot['entrants'].values():
        if not _mapping(entrant) or set(entrant) != {'profile_sha256', 'request_sha256', 'runtime_sha256', 'skills'}:
            return False
        if not all(_digest(entrant[k]) for k in ('profile_sha256', 'request_sha256', 'runtime_sha256')):
            return False
        if not _mapping(entrant['skills']):
            return False
        for skill in entrant['skills'].values():
            if not _mapping(skill) or set(skill) != {'sha256', 'enabled', 'disable_evidence_sha256'}:
                return False
            if skill['sha256'] is not None and not _digest(skill['sha256']):
                return False
            if type(skill['enabled']) is not bool:
                return False
            evidence = skill['disable_evidence_sha256']
            if skill['enabled']:
                if evidence is not None or skill['sha256'] is None:
                    return False
            elif not _digest(evidence):
                return False
    return True


def check(expected, observed):
    """Return complete comparison evidence. No status authorizes a provider call."""
    issues = []
    if not _valid(expected) or not _valid(observed):
        issues.append({'kind': 'invalid_snapshot', 'path': []})
    else:
        def compare(before, after, path):
            if isinstance(before, dict) and isinstance(after, dict):
                for key in sorted(set(before) | set(after)):
                    if key not in before or key not in after:
                        issues.append({'kind': 'inventory_or_field_set_drift', 'path': path + [key]})
                    else:
                        compare(before[key], after[key], path + [key])
            elif before != after:
                disabled = (len(path) >= 5 and path[0] == 'entrants' and path[2] == 'skills'
                            and expected['entrants'][path[1]]['skills'][path[3]]['enabled'] is False)
                issues.append({'kind': 'disabled_skill_drift' if disabled else 'frozen_input_drift', 'path': path})
        compare(expected, observed, [])
    return {'status': 'preflight_failed' if issues else 'preflight_passed',
            'allowed': not issues, 'issues': issues,
            'expected': copy.deepcopy(expected), 'observed': copy.deepcopy(observed)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('expected', type=Path)
    parser.add_argument('observed', type=Path)
    args = parser.parse_args()
    try:
        result = check(json.loads(args.expected.read_text()), json.loads(args.observed.read_text()))
    except (OSError, ValueError):
        result = {'allowed': False, 'status': 'preflight_failed', 'issues': [{'kind': 'unreadable_snapshot', 'path': []}]}
    print(json.dumps(result, sort_keys=True))
    return 0 if result['allowed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
