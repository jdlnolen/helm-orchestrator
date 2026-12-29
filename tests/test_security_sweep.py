import copy
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from security_sweep import errors, unique_object


class SecuritySweepTest(unittest.TestCase):
    def setUp(self):
        digest = 'a' * 64
        self.record = {'snapshot': digest, 'sol': {'verified': True, 'snapshot': digest, 'model': 'gpt-6.1-sol', 'requested_model': 'gpt-6.1-sol', 'receipt': 'c'}, 'reviews': [
            {'role': 'astra', 'model': 'gpt-6.3-astra', 'requested_model': 'gpt-6.3-astra', 'snapshot': digest, 'complete': True, 'requested_effort': 'medium', 'observed_effort': 'unknown', 'receipt': 'a', 'findings': []},
            {'role': 'fable', 'model': 'claude-fable-5-2', 'requested_model': 'claude-fable-5-2', 'snapshot': digest, 'complete': True, 'requested_effort': 'medium', 'observed_effort': 'unknown', 'receipt': 'b', 'findings': []}]}

    def test_complete(self):
        self.assertEqual(errors(self.record, "a" * 64), [])

    def test_blocks_missing_stale_substituted_or_duplicate_review(self):
        for key, value in [('snapshot', 'b'*64), ('model', 'gpt-6.1-sol'), ('receipt', 'a'), ('complete', False)]:
            record = copy.deepcopy(self.record)
            record['reviews'][1][key] = value
            self.assertTrue(errors(record, "a" * 64), key)
        self.record['reviews'].pop()
        self.assertTrue(errors(self.record, "a" * 64))

    def test_blocks_open_high_even_if_accepted(self):
        for disposition in ('open', 'accepted', 'resolved'):
            self.record['reviews'][0]['findings'] = [{'severity':'high', 'disposition':disposition}]
            self.assertTrue(errors(self.record, "a" * 64))

    def test_blocks_missing_sol_verification(self):
        self.record['sol']['verified'] = False
        self.assertTrue(errors(self.record, "a" * 64))

    def test_blocks_stale_packet_and_duplicate_json(self):
        self.assertTrue(errors(self.record, "b" * 64))
        self.record['reviews'][1]['receipt'] = ' a'
        self.assertTrue(errors(self.record, "a" * 64))
        with self.assertRaises(ValueError):
            unique_object([('sol_verified', False), ('sol_verified', True)])

    def test_invalid_and_unresolved_evidence(self):
        for record in (None, [], {}):
            self.assertTrue(errors(record, "a" * 64))
        for finding in ({'severity': 'medium', 'disposition': 'open'}, {'severity': 'unknown'}, None):
            self.record['reviews'][0]['findings'] = [finding]
            self.assertTrue(errors(self.record, "a" * 64))
