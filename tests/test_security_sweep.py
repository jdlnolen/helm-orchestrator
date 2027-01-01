import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
from security_sweep import errors, unique_object

DIGEST = 'a' * 64
TARGET = 'c' * 40
SCOPE = 'whole-tree'
REVISION = 'd' * 40
ONE_REVIEW = 'exactly one Claude Security review required'
WRONG_ROLE = 'Claude Security review role must be anthropic'
RECONCILE = 'Sol reconciliation of the current Claude Security review required'
DISTINCT = 'distinct run and receipt evidence required'


def synthetic_review(role, service, digest):
    return {
        'role': role, 'provider': role, 'service': service, 'version': '0.0-synthetic',
        'status': 'completed', 'complete': True, 'snapshot': digest, 'target': TARGET, 'scope': SCOPE,
        'run_id': role + '-run', 'receipt': role + '-receipt',
        'requested_model': 'provider-default', 'model': 'unknown',
        'requested_effort': 'provider-default', 'observed_effort': 'unknown',
        'coverage': {'complete': True, 'summary': 'Synthetic whole-tree coverage', 'limitations': []},
        'findings': [],
    }


def synthetic_record(digest=DIGEST):
    return {
        'schema': 3,
        'snapshot': digest,
        'reviews': [synthetic_review('anthropic', 'claude-security-plugin', digest)],
        'sol': {
            'verified': True, 'approved': True, 'snapshot': digest,
            'model': 'gpt-6.1-sol', 'requested_model': 'gpt-6.1-sol', 'receipt': 'sol-receipt',
            'reconciled_review_receipts': ['anthropic-receipt'],
        },
        'plugins': {
            'security_guidance': {
                'provider': 'security-guidance@claude-plugins-official', 'snapshot': digest,
                'status': 'not_applicable', 'receipt': 'verified-preflight', 'revision': REVISION,
                'preflight_verified': True, 'actions': [], 'hooks': {}, 'findings': [],
            },
        },
    }


def two_provider_record(schema):
    record = synthetic_record()
    record['schema'] = schema
    record['reviews'].insert(0, synthetic_review('openai', 'daybreak', DIGEST))
    record['sol']['reconciled_review_receipts'] = ['openai-receipt', 'anthropic-receipt']
    return record


class SecuritySweepTest(unittest.TestCase):
    def setUp(self):
        self.record = synthetic_record()

    def verify(self, record, digest=DIGEST, actions=None):
        return errors(record, digest, TARGET, SCOPE, actions or [])

    def changed_review(self, **changes):
        record = copy.deepcopy(self.record)
        record['reviews'][0].update(changes)
        return record

    def add_hooks(self, actions):
        guidance = self.record['plugins']['security_guidance']
        guidance.update(actions=list(actions), status='completed')
        guidance['hooks'] = {action: {'status': 'completed', 'receipt': action + '-receipt', 'snapshot': DIGEST,
                                      'revision': REVISION, 'covers_all_actions': True} for action in actions}
        return guidance

    def test_accepts_one_claude_security_review_from_either_service(self):
        self.assertEqual(len(self.record['reviews']), 1)
        for service in ('claude-security-plugin', 'claude-security-repo-scanner'):
            with self.subTest(service=service):
                self.assertEqual(self.verify(self.changed_review(service=service)), [])

    def test_accepts_truthful_model_metadata_and_limitations(self):
        for requested, served in (('unknown', 'unknown'), ('synthetic-model-a', 'synthetic-model-b')):
            with self.subTest(requested=requested):
                record = self.changed_review(requested_model=requested, model=served,
                                             requested_effort='high', observed_effort='unknown')
                self.assertEqual(self.verify(record), [])
        self.record['reviews'][0]['coverage']['limitations'] = ['Synthetic generated file was not applicable']
        self.assertEqual(self.verify(self.record), [])

    def test_review_may_use_its_run_id_as_its_receipt(self):
        self.assertEqual(self.verify(self.changed_review(run_id='anthropic-receipt')), [])

    def test_blocks_absent_duplicate_or_additional_reviews(self):
        review = self.record['reviews'][0]
        distinct = dict(review, run_id='second-run', receipt='second-receipt')
        for reviews in ([], [review, review], [review, distinct]):
            with self.subTest(count=len(reviews)):
                self.assertEqual(self.verify(dict(self.record, reviews=reviews)), [ONE_REVIEW])
        del self.record['reviews']
        self.assertEqual(self.verify(self.record), [ONE_REVIEW])

    def test_blocks_wrong_role_or_provider(self):
        for role in ('openai', 'sol', 'security_guidance', 'Anthropic', [], None):
            with self.subTest(role=role):
                self.assertEqual(self.verify(self.changed_review(role=role)), [WRONG_ROLE])
        other = dict(self.record, reviews=[synthetic_review('openai', 'daybreak', DIGEST)])
        self.assertEqual(self.verify(other), [WRONG_ROLE])
        for provider in ('openai', None):
            with self.subTest(provider=provider):
                self.assertIn('anthropic: provider mismatch', self.verify(self.changed_review(provider=provider)))

    def test_blocks_wrong_service(self):
        for service in ('daybreak', 'security-guidance', 'security-guidance@claude-plugins-official',
                        'gpt-6.1-sol', 'native-model-chat', [], None):
            with self.subTest(service=service):
                self.assertIn('anthropic: unsupported security service',
                              self.verify(self.changed_review(service=service)))

    def test_blocks_duplicate_runs_and_receipts(self):
        for value in ('sol-receipt', 'SOL-Receipt', 'verified-preflight', 'Verified-Preflight'):
            with self.subTest(run_id=value):
                self.assertIn(DISTINCT, self.verify(self.changed_review(run_id=value)))
            with self.subTest(receipt=value):
                record = self.changed_review(receipt=value)
                record['sol']['reconciled_review_receipts'] = [value]
                self.assertEqual(self.verify(record), [DISTINCT])
        for value in ('anthropic-run', 'ANTHROPIC-RECEIPT', 'Verified-Preflight'):
            with self.subTest(sol_receipt=value):
                record = copy.deepcopy(self.record)
                record['sol']['receipt'] = value
                self.assertEqual(self.verify(record), [DISTINCT])

    def test_blocks_wrong_snapshot_target_or_scope(self):
        self.assertIn('anthropic: stale review', self.verify(self.changed_review(snapshot='b' * 64)))
        for changes in ({'target': 'e' * 40}, {'scope': 'other-scope'}):
            with self.subTest(changes=changes):
                self.assertIn('anthropic: review of exact candidate and scope required',
                              self.verify(self.changed_review(**changes)))
        self.assertEqual(self.verify(self.record, 'b' * 64), ['stale snapshot digest'])
        for target, scope in (('main', SCOPE), (None, SCOPE), (TARGET, ''), (TARGET, ' whole-tree')):
            self.assertIn('independently pinned scan target and scope required',
                          errors(self.record, DIGEST, target, scope, []))

    def test_blocks_incomplete_review_or_coverage_without_findings(self):
        for changes in ({'status': 'running'}, {'status': 'partial'}, {'complete': False}, {'complete': 1}):
            with self.subTest(changes=changes):
                self.assertIn('anthropic: incomplete review', self.verify(self.changed_review(**changes)))
        complete = {'complete': True, 'summary': 'Synthetic coverage', 'limitations': []}
        for coverage in (None, [], {}, dict(complete, complete=False), dict(complete, complete=1),
                         dict(complete, summary=' '), dict(complete, limitations=None),
                         dict(complete, limitations='none'), dict(complete, limitations=['']),
                         dict(complete, limitations=[7])):
            with self.subTest(coverage=coverage):
                self.assertIn('anthropic: complete verified coverage required',
                              self.verify(self.changed_review(coverage=coverage)))

    def test_completion_evidence_cannot_replace_or_accompany_coverage(self):
        rejected = 'anthropic: completion_evidence is not accepted'
        for evidence in ({'native_status': 'completed', 'finding_count': 0}, {}, None, 'completed'):
            with self.subTest(evidence=evidence):
                record = self.changed_review(completion_evidence=evidence)
                self.assertEqual(self.verify(record), [rejected])
                del record['reviews'][0]['coverage']
                self.assertEqual(self.verify(record),
                                 [rejected, 'anthropic: complete verified coverage required'])

    def test_blocks_other_schemas_and_two_provider_receipts(self):
        for schema in (None, 1, 2, 4, '3', 3.0, True):
            with self.subTest(schema=schema):
                self.assertEqual(self.verify(dict(self.record, schema=schema)), ['receipt schema 3 required'])
        self.assertEqual(self.verify(two_provider_record(2)), ['receipt schema 3 required'])
        self.assertEqual(self.verify(two_provider_record(3)), [ONE_REVIEW])
        del self.record['schema']
        self.assertEqual(self.verify(self.record), ['receipt schema 3 required'])

    def test_requires_sol_verification_and_approval(self):
        for changes in ({'verified': False}, {'verified': 1}, {'snapshot': 'b' * 64}, {'model': 'unknown'},
                        {'requested_model': 'unknown'}, {'receipt': ''}, {'receipt': ' sol-receipt'}):
            with self.subTest(changes=changes):
                record = copy.deepcopy(self.record)
                record['sol'].update(changes)
                self.assertIn('Sol verification required', self.verify(record))
        for approved in (False, None, 'true'):
            record = copy.deepcopy(self.record)
            record['sol']['approved'] = approved
            self.assertIn('Sol approval required', self.verify(record))
        del self.record['sol']
        self.assertIn('Sol verification required', self.verify(self.record))

    def test_requires_sol_reconciliation_of_the_current_review(self):
        for receipts in (None, [], 'anthropic-receipt', ['other-receipt'], ['sol-receipt'], [7],
                         ['anthropic-receipt', 'anthropic-receipt'], ['openai-receipt', 'anthropic-receipt']):
            with self.subTest(receipts=receipts):
                record = copy.deepcopy(self.record)
                record['sol']['reconciled_review_receipts'] = receipts
                self.assertEqual(self.verify(record), [RECONCILE])
        record = self.changed_review(receipt=None)
        record['sol']['reconciled_review_receipts'] = [None]
        self.assertIn(RECONCILE, self.verify(record))

    def test_blocks_high_and_critical_with_any_disposition(self):
        for severity in ('high', 'critical'):
            for disposition in ('open', 'accepted', 'resolved'):
                with self.subTest(severity=severity, disposition=disposition):
                    finding = {'severity': severity, 'disposition': disposition, 'rationale': 'Synthetic rationale'}
                    self.assertIn(f'anthropic: blocking {severity} finding on current snapshot',
                                  self.verify(self.changed_review(findings=[finding])))
                    record = copy.deepcopy(self.record)
                    record['plugins']['security_guidance']['findings'] = [finding]
                    self.assertIn(f'security_guidance: blocking {severity} finding on current snapshot',
                                  self.verify(record))

    def test_other_findings_require_reasoned_disposition(self):
        for finding in ({'severity': 'medium', 'disposition': 'open'}, {'severity': 'low', 'disposition': 'accepted'},
                        {'severity': 'unknown'}, None):
            self.assertTrue(self.verify(self.changed_review(findings=[finding])), finding)
        for severity in ('medium', 'low'):
            accepted = {'severity': severity, 'disposition': 'accepted', 'rationale': 'Synthetic accepted risk'}
            self.assertEqual(self.verify(self.changed_review(findings=[accepted])), [])

    def test_blocks_malformed_records(self):
        for record in (None, [], {}, 'record'):
            self.assertTrue(self.verify(record))
        for reviews in (None, {}, [None], ['review'], [None, None]):
            self.assertEqual(self.verify(dict(self.record, reviews=reviews)), [ONE_REVIEW])
        self.assertEqual(self.verify(dict(self.record, reviews=[{}])), [WRONG_ROLE])
        for field in ('version', 'run_id', 'receipt', 'requested_model', 'model', 'requested_effort', 'observed_effort'):
            for value in (None, '', ' ', 7, []):
                with self.subTest(field=field, value=value):
                    self.assertTrue(self.verify(self.changed_review(**{field: value})))
        for field in ('version', 'run_id', 'receipt'):
            self.assertIn('anthropic: missing verified ' + field,
                          self.verify(self.changed_review(**{field: ' padded'})))
        self.assertIn('anthropic: missing findings', self.verify(self.changed_review(findings=None)))
        with self.assertRaises(ValueError):
            unique_object([('approved', False), ('approved', True)])

    def test_blocks_missing_or_stale_guidance_evidence(self):
        for field, value in (('provider', 'other'), ('snapshot', 'b' * 64), ('receipt', ''), ('status', 'failed'),
                             ('revision', 'main'), ('preflight_verified', False), ('actions', ['edit', 'stop'])):
            with self.subTest(field=field):
                record = copy.deepcopy(self.record)
                record['plugins']['security_guidance'][field] = value
                self.assertTrue(any('security_guidance' in problem for problem in self.verify(record)))
        extra = dict(self.record['plugins'], daybreak={})
        for plugins in (None, {}, extra):
            self.assertIn('Security Guidance evidence required', self.verify(dict(self.record, plugins=plugins)))

    def test_claude_writes_require_completed_hooks(self):
        actions = ['edit', 'stop']
        guidance = self.add_hooks(actions)
        self.assertEqual(self.verify(self.record, actions=actions), [])
        for field, value in (('status', 'skipped'), ('snapshot', 'b' * 64), ('revision', 'e' * 40),
                             ('covers_all_actions', False), ('receipt', '')):
            with self.subTest(field=field):
                record = copy.deepcopy(self.record)
                record['plugins']['security_guidance']['hooks']['edit'][field] = value
                self.assertIn('security_guidance: incomplete hook report', self.verify(record, actions=actions))
        for value in ('anthropic-receipt', 'Anthropic-Run', 'SOL-RECEIPT', 'verified-preflight', 'Edit-Receipt'):
            with self.subTest(hook_receipt=value):
                guidance['hooks']['stop']['receipt'] = value
                self.assertEqual(self.verify(self.record, actions=actions), [DISTINCT])
        del guidance['hooks']['stop']
        self.assertIn('security_guidance: missing applicable hook reports', self.verify(self.record, actions=actions))

    def test_edit_requires_stop_and_hooks_do_not_replace_claude_security(self):
        self.add_hooks(['edit'])
        self.assertIn('security_guidance: edited candidate requires completed Stop review',
                      self.verify(self.record, actions=['edit']))
        self.add_hooks(['edit', 'stop'])
        self.record['reviews'].pop()
        self.assertEqual(self.verify(self.record, actions=['edit', 'stop']), [ONE_REVIEW])

    def test_cli_requires_isolation_current_packet_and_unique_keys(self):
        with tempfile.TemporaryDirectory() as folder:
            packet = Path(folder) / 'packet'
            packet.write_bytes(b'synthetic packet')
            digest = hashlib.sha256(packet.read_bytes()).hexdigest()
            receipt = Path(folder) / 'receipt.json'
            valid = json.dumps(synthetic_record(digest))

            def run(content, flags=('-I', '-B'), snapshot=digest):
                receipt.write_text(content, encoding='utf-8')
                return subprocess.run(
                    [sys.executable, *flags, str(SCRIPTS / 'security_sweep.py'), str(receipt), '--packet', str(packet),
                     '--snapshot', snapshot, '--target', TARGET, '--scope', SCOPE, '--claude-actions', 'none'],
                    capture_output=True, text=True, check=False)

            passed = run(valid)
            self.assertEqual(passed.returncode, 0, passed.stdout + passed.stderr)
            self.assertEqual(json.loads(passed.stdout), {'consistent': True, 'errors': [],
                                                         'authentication': 'host verification required'})
            nonisolated = run(valid, flags=('-B',))
            self.assertNotEqual(nonisolated.returncode, 0)
            self.assertIn('python3 -I -B', nonisolated.stderr)
            mismatch = run(valid, snapshot='b' * 64)
            self.assertEqual(mismatch.returncode, 1)
            self.assertIn('packet digest mismatch', mismatch.stdout)
            stale = run(json.dumps(synthetic_record('b' * 64)))
            self.assertEqual(stale.returncode, 1)
            self.assertIn('stale snapshot digest', stale.stdout)
            legacy = run(json.dumps(dict(synthetic_record(digest), schema=2)))
            self.assertEqual(legacy.returncode, 1)
            self.assertIn('receipt schema 3 required', legacy.stdout)
            duplicate = run(valid.replace('{', '{"schema": 3, ', 1))
            self.assertEqual(duplicate.returncode, 1)
            self.assertIn('unreadable receipt', duplicate.stdout)


if __name__ == '__main__':
    unittest.main()
