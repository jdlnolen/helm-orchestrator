import copy
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from security_sweep import errors, unique_object


class SecuritySweepTest(unittest.TestCase):
    def verify(self, record, digest, actions=None):
        return errors(record, digest, 'c' * 40, 'whole-tree', actions or [])

    def setUp(self):
        digest = 'a' * 64
        plugins = {
            'daybreak': {'provider': 'defense-factory@openai-curated-remote', 'version': '0.1.24', 'snapshot': digest, 'status': 'completed', 'receipt': 'scan-1', 'target': 'c' * 40, 'scope': 'whole-tree', 'findings': []},
            'security_guidance': {'provider': 'security-guidance@claude-plugins-official', 'snapshot': digest, 'status': 'not_applicable', 'receipt': 'verified-preflight', 'revision': 'd' * 40, 'preflight_verified': True, 'actions': [], 'hooks': {}, 'findings': []},
        }
        self.record = {'plugins': plugins, 'snapshot': digest, 'sol': {'verified': True, 'snapshot': digest, 'model': 'gpt-6.1-sol', 'requested_model': 'gpt-6.1-sol', 'receipt': 'c'}, 'reviews': [
            {'role': 'astra', 'model': 'gpt-6.3-astra', 'requested_model': 'gpt-6.3-astra', 'snapshot': digest, 'complete': True, 'requested_effort': 'medium', 'observed_effort': 'unknown', 'receipt': 'a', 'findings': []},
            {'role': 'fable', 'model': 'claude-fable-5-2', 'requested_model': 'claude-fable-5-2', 'snapshot': digest, 'complete': True, 'requested_effort': 'medium', 'observed_effort': 'unknown', 'receipt': 'b', 'findings': []}]}

    def test_complete(self):
        self.assertEqual(self.verify(self.record, "a" * 64), [])

    def test_blocks_missing_stale_substituted_or_duplicate_review(self):
        for key, value in [('snapshot', 'b'*64), ('model', 'gpt-6.1-sol'), ('receipt', 'a'), ('complete', False)]:
            record = copy.deepcopy(self.record)
            record['reviews'][1][key] = value
            self.assertTrue(self.verify(record, "a" * 64), key)
        self.record['reviews'].pop()
        self.assertTrue(self.verify(self.record, "a" * 64))

    def test_blocks_open_high_even_if_accepted(self):
        for disposition in ('open', 'accepted', 'resolved'):
            self.record['reviews'][0]['findings'] = [{'severity':'high', 'disposition':disposition}]
            self.assertTrue(self.verify(self.record, "a" * 64))

    def test_blocks_missing_sol_verification(self):
        self.record['sol']['verified'] = False
        self.assertTrue(self.verify(self.record, "a" * 64))

    def test_blocks_stale_packet_and_duplicate_json(self):
        self.assertTrue(self.verify(self.record, "b" * 64))
        self.record['reviews'][1]['receipt'] = ' a'
        self.assertTrue(self.verify(self.record, "a" * 64))
        with self.assertRaises(ValueError):
            unique_object([('sol_verified', False), ('sol_verified', True)])

    def test_invalid_and_unresolved_evidence(self):
        for record in (None, [], {}):
            self.assertTrue(self.verify(record, "a" * 64))
        for finding in ({'severity': 'medium', 'disposition': 'open'}, {'severity': 'unknown'}, None):
            self.record['reviews'][0]['findings'] = [finding]
            self.assertTrue(self.verify(self.record, "a" * 64))

    def test_blocks_missing_incomplete_or_stale_plugin_evidence(self):
        for role, field, value in [
            ('daybreak', 'status', 'running'), ('daybreak', 'snapshot', 'b' * 64),
            ('daybreak', 'target', 'e' * 40), ('daybreak', 'scope', 'other-scope'), ('security_guidance', 'actions', ['edit', 'stop']),
            ('security_guidance', 'status', 'failed'), ('security_guidance', 'receipt', ''),
        ]:
            record = copy.deepcopy(self.record)
            record['plugins'][role][field] = value
            self.assertTrue(any(role in problem for problem in self.verify(record, 'a' * 64)), (role, field))
        self.record['plugins'].pop('daybreak')
        self.assertIn('Daybreak and Security Guidance evidence required', self.verify(self.record, 'a' * 64))

    def test_blocks_high_plugin_finding(self):
        self.record['plugins']['daybreak']['findings'] = [{'severity': 'high', 'disposition': 'resolved'}]
        self.assertIn('daybreak: blocking high finding on current snapshot', self.verify(self.record, 'a' * 64))

    def test_guidance_with_claude_writes_requires_completed_hooks(self):
        guidance = self.record['plugins']['security_guidance']
        guidance.update(actions=['edit', 'stop'], status='completed')
        self.assertIn('security_guidance: missing applicable hook reports', self.verify(self.record, 'a' * 64, ['edit', 'stop']))
        guidance['hooks'] = {action: {'status': 'completed', 'receipt': action + '-receipt', 'snapshot': 'a' * 64, 'revision': 'd' * 40, 'covers_all_actions': True} for action in ['edit', 'stop']}
        self.assertEqual(self.verify(self.record, 'a' * 64, ['edit', 'stop']), [])

    def test_blocks_duplicate_provider_receipt_and_unverified_preflight(self):
        self.record['plugins']['daybreak']['receipt'] = 'a'
        self.assertIn('distinct provider evidence receipts required', self.verify(self.record, 'a' * 64))
        self.record['plugins']['security_guidance']['preflight_verified'] = False
        self.assertIn('security_guidance: verified preflight and action history required', self.verify(self.record, 'a' * 64))
