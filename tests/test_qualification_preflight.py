"""Bounded synthetic batch checks. No provider or project calls."""
import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import qualification_preflight as qp

A = 'a' * 64
B = 'b' * 64

def snapshot():
    entrant = {'profile_sha256': A, 'request_sha256': A, 'runtime_sha256': A,
               'skills': {'/synthetic/skill/SKILL.md': {'sha256': A, 'enabled': False, 'disable_evidence_sha256': A}}}
    return {'schema': 'helm.qualification-preflight.v1', 'inputs': {'task': A},
            'entrants': {'claude': copy.deepcopy(entrant), 'codex': copy.deepcopy(entrant)}}

class BatchPreflightTests(unittest.TestCase):
    def test_batch_checks_later_entrant_before_any_provider_call(self):
        expected = snapshot(); observed = snapshot()
        observed['entrants']['codex']['skills']['/synthetic/skill/SKILL.md']['sha256'] = B
        calls = []
        result = qp.check(expected, observed)
        if result['allowed']:
            calls.append('claude')
        self.assertEqual(calls, [])
        self.assertEqual(result['status'], 'preflight_failed')
        self.assertIn('disabled_skill_drift', [x['kind'] for x in result['issues']])
        self.assertEqual(result['observed'], observed)
        self.assertEqual(result['expected'], expected)

    def test_exact_batch_passes(self):
        self.assertTrue(qp.check(snapshot(), snapshot())['allowed'])

    def test_missing_entrant_and_prompt_or_nested_profile_changes_block(self):
        for change in ('missing', 'profile_sha256', 'request_sha256', 'runtime_sha256'):
            with self.subTest(change=change):
                s = snapshot()
                if change == 'missing': del s['entrants']['codex']
                else: s['entrants']['codex'][change] = B
                self.assertFalse(qp.check(snapshot(), s)['allowed'])

    def test_no_silent_enabled_skill_or_inventory_changes(self):
        for field, value in [('enabled', True), ('disable_evidence_sha256', None), ('sha256', None)]:
            s = snapshot(); s['entrants']['codex']['skills']['/synthetic/skill/SKILL.md'][field] = value
            self.assertFalse(qp.check(snapshot(), s)['allowed'])
        s = snapshot(); s['entrants']['codex']['skills']['/new'] = copy.deepcopy(next(iter(s['entrants']['codex']['skills'].values())))
        self.assertFalse(qp.check(snapshot(), s)['allowed'])

    def test_all_frozen_inputs_are_bound(self):
        s = snapshot(); s['inputs']['task'] = B
        self.assertFalse(qp.check(snapshot(), s)['allowed'])

    def test_mid_batch_drift_does_not_reset_attempt_ledger(self):
        expected = snapshot(); ledger = []
        if qp.check(expected, snapshot())['allowed']: ledger.append('claude-send-attempt')
        s = snapshot(); s['entrants']['codex']['request_sha256'] = B
        if qp.check(expected, s)['allowed']: ledger.append('codex-send-attempt')
        self.assertEqual(ledger, ['claude-send-attempt'])
        self.assertEqual(qp.check(expected, s)['expected'], expected)

    def test_malformed_or_uncertain_observations_fail_closed(self):
        for malformed in (None, {}, [], {'entrants': []}):
            self.assertFalse(qp.check(snapshot(), malformed)['allowed'])
        for field, value in [('enabled', None), ('sha256', 'bad'), ('disable_evidence_sha256', None)]:
            s = snapshot(); s['entrants']['codex']['skills']['/synthetic/skill/SKILL.md'][field] = value
            self.assertFalse(qp.check(snapshot(), s)['allowed'])

    def test_returned_evidence_does_not_share_mutable_inputs(self):
        s = snapshot(); r = qp.check(s, s); s['inputs']['task'] = B
        self.assertEqual(r['expected']['inputs']['task'], A)

class AdditionalBoundaryTests(unittest.TestCase):
    def test_valid_enable_transition_is_still_drift(self):
        s = snapshot()
        entry = s['entrants']['codex']['skills']['/synthetic/skill/SKILL.md']
        entry.update(enabled=True, disable_evidence_sha256=None)
        result = qp.check(snapshot(), s)
        self.assertFalse(result['allowed'])
        self.assertNotEqual(result['issues'][0]['kind'], 'invalid_snapshot')

    def test_each_role_profile_remains_a_separate_call(self):
        frozen = snapshot()
        frozen['entrants']['claude-coach'] = copy.deepcopy(frozen['entrants']['claude'])
        observed = copy.deepcopy(frozen)
        observed['entrants']['claude-coach']['profile_sha256'] = B
        self.assertFalse(qp.check(frozen, observed)['allowed'])
        self.assertEqual(len(qp.check(frozen, frozen)['expected']['entrants']), 3)

if __name__ == '__main__': unittest.main()
