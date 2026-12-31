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
        'schema': 2,
        'snapshot': digest,
        'reviews': [
            synthetic_review('openai', 'daybreak', digest),
            synthetic_review('anthropic', 'claude-security-plugin', digest),
        ],
        'sol': {
            'verified': True, 'approved': True, 'snapshot': digest,
            'model': 'gpt-6.1-sol', 'requested_model': 'gpt-6.1-sol', 'receipt': 'sol-receipt',
            'reconciled_review_receipts': ['openai-receipt', 'anthropic-receipt'],
        },
        'plugins': {
            'security_guidance': {
                'provider': 'security-guidance@claude-plugins-official', 'snapshot': digest,
                'status': 'not_applicable', 'receipt': 'verified-preflight', 'revision': REVISION,
                'preflight_verified': True, 'actions': [], 'hooks': {}, 'findings': [],
            },
        },
    }


class SecuritySweepTest(unittest.TestCase):
    def setUp(self):
        self.record = synthetic_record()

    def verify(self, record, digest=DIGEST, actions=None):
        return errors(record, digest, TARGET, SCOPE, actions or [])

    def changed_review(self, index, **changes):
        record = copy.deepcopy(self.record)
        record['reviews'][index].update(changes)
        return record

    def add_hooks(self, actions):
        guidance = self.record['plugins']['security_guidance']
        guidance.update(actions=list(actions), status='completed')
        guidance['hooks'] = {action: {'status': 'completed', 'receipt': action + '-receipt', 'snapshot': DIGEST,
                                      'revision': REVISION, 'covers_all_actions': True} for action in actions}
        return guidance

    def test_accepts_either_anthropic_service(self):
        for service in ('claude-security-plugin', 'claude-security-repo-scanner'):
            with self.subTest(service=service):
                self.assertEqual(self.verify(self.changed_review(1, service=service)), [])

    def test_accepts_truthful_model_metadata_and_limitations(self):
        for requested, served in (('unknown', 'unknown'), ('synthetic-model-a', 'synthetic-model-b')):
            for index in (0, 1):
                with self.subTest(requested=requested, index=index):
                    record = self.changed_review(index, requested_model=requested, model=served,
                                                 requested_effort='high', observed_effort='unknown')
                    self.assertEqual(self.verify(record), [])
        self.record['reviews'][1]['coverage']['limitations'] = ['Synthetic generated file was not applicable']
        self.assertEqual(self.verify(self.record), [])

    def test_review_may_use_its_run_id_as_its_receipt(self):
        self.assertEqual(self.verify(self.changed_review(0, run_id='openai-receipt')), [])

    def test_blocks_missing_or_same_provider(self):
        for reviews in (self.record['reviews'][:1], self.record['reviews'][1:], []):
            record = dict(self.record, reviews=reviews)
            self.assertIn('two independent provider reviews required', self.verify(record))
        same = self.changed_review(1, role='openai', provider='openai', service='daybreak')
        self.assertIn('one OpenAI and one Anthropic review required', self.verify(same))
        relabeled = self.changed_review(1, provider='openai')
        self.assertIn('anthropic: provider mismatch', self.verify(relabeled))

    def test_blocks_wrong_service(self):
        for index, role, services in (
            (0, 'openai', ('claude-security-plugin', 'native-model-chat', None)),
            (1, 'anthropic', ('daybreak', 'security-guidance', 'security-guidance@claude-plugins-official',
                              'native-model-chat', [], None)),
        ):
            for service in services:
                with self.subTest(role=role, service=service):
                    self.assertIn(role + ': unsupported security service',
                                  self.verify(self.changed_review(index, service=service)))

    def test_blocks_duplicate_runs_and_receipts(self):
        message = 'distinct run and receipt evidence required'
        for field, value in (('run_id', 'openai-run'), ('run_id', 'OPENAI-RUN'), ('run_id', 'openai-receipt'),
                             ('run_id', 'sol-receipt'), ('run_id', 'verified-preflight')):
            with self.subTest(field=field, value=value):
                self.assertIn(message, self.verify(self.changed_review(1, **{field: value})))
        for value in ('openai-receipt', 'OpenAI-Receipt', 'openai-run', 'sol-receipt', 'verified-preflight'):
            with self.subTest(receipt=value):
                record = self.changed_review(1, receipt=value)
                record['sol']['reconciled_review_receipts'] = ['openai-receipt', value]
                self.assertIn(message, self.verify(record))

    def test_blocks_wrong_snapshot_target_or_scope(self):
        for index, role in enumerate(('openai', 'anthropic')):
            with self.subTest(role=role):
                self.assertIn(role + ': stale review', self.verify(self.changed_review(index, snapshot='b' * 64)))
                for changes in ({'target': 'e' * 40}, {'scope': 'other-scope'}):
                    self.assertIn(role + ': review of exact candidate and scope required',
                                  self.verify(self.changed_review(index, **changes)))
        self.assertEqual(self.verify(self.record, 'b' * 64), ['stale snapshot digest'])
        for target, scope in (('main', SCOPE), (None, SCOPE), (TARGET, ''), (TARGET, ' whole-tree')):
            self.assertIn('independently pinned scan target and scope required',
                          errors(self.record, DIGEST, target, scope, []))

    def test_blocks_incomplete_review_or_coverage_without_findings(self):
        for index, role in enumerate(('openai', 'anthropic')):
            for changes in ({'status': 'running'}, {'status': 'partial'}, {'complete': False}, {'complete': 1}):
                with self.subTest(role=role, changes=changes):
                    self.assertIn(role + ': incomplete review', self.verify(self.changed_review(index, **changes)))
            complete = {'complete': True, 'summary': 'Synthetic coverage', 'limitations': []}
            for coverage in (None, [], {}, dict(complete, complete=False), dict(complete, summary=' '),
                             dict(complete, limitations=None), dict(complete, limitations='none'),
                             dict(complete, limitations=['']), dict(complete, limitations=[7])):
                with self.subTest(role=role, coverage=coverage):
                    self.assertIn(role + ': complete verified coverage required',
                                  self.verify(self.changed_review(index, coverage=coverage)))

    def test_blocks_legacy_schema(self):
        for schema in (None, 1, 3, '2', 2.0, True):
            with self.subTest(schema=schema):
                self.assertEqual(self.verify(dict(self.record, schema=schema)), ['receipt schema 2 required'])
        legacy = copy.deepcopy(self.record)
        for review, role in zip(legacy['reviews'], ('astra', 'fable')):
            review['role'] = role
        self.assertIn('one OpenAI and one Anthropic review required', self.verify(legacy))
        del legacy['schema']
        self.assertEqual(self.verify(legacy), ['receipt schema 2 required'])
        self.record['plugins']['daybreak'] = {}
        self.assertIn('Security Guidance evidence required', self.verify(self.record))

    def native_record(self, findings=(), **evidence):
        """A Daybreak review with native completion evidence and no coverage claim."""
        record = copy.deepcopy(self.record)
        review = record['reviews'][0]
        del review['coverage']
        review['findings'] = list(findings)
        review['completion_evidence'] = {
            'kind': 'daybreak-native-completion', 'native_status': 'completed',
            'finding_count': len(review['findings']), 'source_coverage': 'unknown',
            'limitations': ['File-level source coverage is not established by native completion.'],
        }
        review['completion_evidence'].update(evidence)
        return record

    def test_accepts_daybreak_native_completion_without_findings(self):
        self.assertEqual(self.verify(self.native_record()), [])

    def test_native_completion_is_only_for_openai_daybreak(self):
        message = ': native completion evidence is valid only for OpenAI Daybreak'
        evidence = self.native_record()['reviews'][0]['completion_evidence']
        for service in ('claude-security-plugin', 'claude-security-repo-scanner', 'daybreak'):
            with self.subTest(service=service):
                record = self.changed_review(1, service=service, completion_evidence=evidence)
                del record['reviews'][1]['coverage']
                self.assertIn('anthropic' + message, self.verify(record))
        for changes in ({'service': 'native-model-chat'}, {'service': None}, {'provider': 'anthropic'}):
            with self.subTest(changes=changes):
                record = self.native_record()
                record['reviews'][0].update(changes)
                self.assertIn('openai' + message, self.verify(record))

    def test_native_completion_rejects_mixed_or_missing_evidence(self):
        for coverage in (self.record['reviews'][0]['coverage'], None):
            with self.subTest(coverage=coverage):
                record = self.native_record()
                record['reviews'][0]['coverage'] = coverage
                self.assertIn('openai: use coverage or completion_evidence, not both', self.verify(record))
        record = self.native_record()
        del record['reviews'][0]['completion_evidence']
        self.assertIn('openai: complete verified coverage required', self.verify(record))
        record = self.native_record()
        record['reviews'][1]['coverage']['complete'] = False
        self.assertIn('anthropic: complete verified coverage required', self.verify(record))

    def test_native_completion_rejects_malformed_evidence(self):
        message = 'openai: invalid native completion evidence'
        for changes in ({'kind': 'other'}, {'native_status': 'queued'}, {'native_status': 'running'},
                        {'native_status': 'partial'}, {'native_status': 'failed'}, {'source_coverage': 'complete'},
                        {'limitations': []}, {'limitations': None}, {'limitations': 'none'}, {'limitations': [' ']},
                        {'limitations': [7]}, {'report': 'extra'}):
            with self.subTest(changes=changes):
                self.assertIn(message, self.verify(self.native_record(**changes)))
        for field in ('kind', 'native_status', 'finding_count', 'source_coverage', 'limitations'):
            with self.subTest(missing=field):
                record = self.native_record()
                del record['reviews'][0]['completion_evidence'][field]
                self.assertIn(message, self.verify(record))
        for evidence in (None, [], 'completed'):
            with self.subTest(evidence=evidence):
                record = self.native_record()
                record['reviews'][0]['completion_evidence'] = evidence
                self.assertIn(message, self.verify(record))

    def test_native_completion_count_must_match_findings(self):
        message = 'openai: finding_count must equal the number of findings'
        finding = {'severity': 'low', 'disposition': 'resolved', 'rationale': 'Synthetic correction',
                   'detail_reference': 'synthetic-detail'}
        for count in (False, 1, -1, 0.0, '0', None):
            with self.subTest(count=count):
                self.assertIn(message, self.verify(self.native_record(finding_count=count)))
        for count in (True, 0, 2, 1.0):
            with self.subTest(count=count, findings=1):
                self.assertIn(message, self.verify(self.native_record([finding], finding_count=count)))
        record = self.native_record()
        record['reviews'][0]['findings'] = None
        self.assertIn(message, self.verify(record))
        self.assertIn('openai: missing findings', self.verify(record))

    def test_native_findings_require_details_and_disposition(self):
        finding = {'severity': 'medium', 'disposition': 'resolved', 'rationale': 'Synthetic correction',
                   'detail_reference': 'synthetic-detail'}
        self.assertEqual(self.verify(self.native_record([finding])), [])
        for reference in (None, '', ' ', 7):
            with self.subTest(reference=reference):
                self.assertIn('openai: finding detail reference required',
                              self.verify(self.native_record([dict(finding, detail_reference=reference)])))
        for changes in ({'disposition': 'open'}, {'rationale': ''}):
            with self.subTest(changes=changes):
                self.assertIn('openai: unresolved medium finding',
                              self.verify(self.native_record([dict(finding, **changes)])))
        self.assertIn('openai: blocking high finding on current snapshot',
                      self.verify(self.native_record([dict(finding, severity='high')])))

    def test_native_completion_keeps_common_checks(self):
        duplicate = 'distinct run and receipt evidence required'
        for changes, message in (
            ({'status': 'queued'}, 'openai: incomplete review'),
            ({'status': 'running'}, 'openai: incomplete review'),
            ({'status': 'partial'}, 'openai: incomplete review'),
            ({'status': 'failed'}, 'openai: incomplete review'),
            ({'complete': False}, 'openai: incomplete review'),
            ({'complete': 1}, 'openai: incomplete review'),
            ({'snapshot': 'b' * 64}, 'openai: stale review'),
            ({'target': 'e' * 40}, 'openai: review of exact candidate and scope required'),
            ({'scope': 'other-scope'}, 'openai: review of exact candidate and scope required'),
            ({'version': ''}, 'openai: missing verified version'),
            ({'run_id': None}, 'openai: missing verified run_id'),
            ({'receipt': ' padded'}, 'openai: missing verified receipt'),
            ({'run_id': 'ANTHROPIC-RUN'}, duplicate),
            ({'run_id': 'Anthropic-Receipt'}, duplicate),
        ):
            with self.subTest(changes=changes):
                record = self.native_record()
                record['reviews'][0].update(changes)
                problems = self.verify(record)
                self.assertIn(message, problems)
                self.assertNotIn('openai: complete verified coverage required', problems)
        for field, message in (('sol', 'Sol verification required'),
                               ('plugins', 'Security Guidance evidence required')):
            with self.subTest(missing=field):
                record = self.native_record()
                del record[field]
                self.assertEqual(self.verify(record), [message])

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

    def test_requires_sol_reconciliation_of_both_reviews(self):
        for receipts in (None, [], ['openai-receipt'], ['openai-receipt', 'openai-receipt'],
                         ['openai-receipt', 'sol-receipt'], ['openai-receipt', 7],
                         ['openai-receipt', 'anthropic-receipt', 'extra-receipt']):
            with self.subTest(receipts=receipts):
                record = copy.deepcopy(self.record)
                record['sol']['reconciled_review_receipts'] = receipts
                self.assertIn('Sol reconciliation of both current reviews required', self.verify(record))
        self.record['sol']['reconciled_review_receipts'].reverse()
        self.assertEqual(self.verify(self.record), [])

    def test_blocks_high_and_critical_with_any_disposition(self):
        for severity in ('high', 'critical'):
            for disposition in ('open', 'accepted', 'resolved'):
                finding = {'severity': severity, 'disposition': disposition, 'rationale': 'Synthetic rationale'}
                for index, role in enumerate(('openai', 'anthropic')):
                    self.assertIn(f'{role}: blocking {severity} finding on current snapshot',
                                  self.verify(self.changed_review(index, findings=[finding])))
                record = copy.deepcopy(self.record)
                record['plugins']['security_guidance']['findings'] = [finding]
                self.assertIn(f'security_guidance: blocking {severity} finding on current snapshot', self.verify(record))

    def test_other_findings_require_reasoned_disposition(self):
        for finding in ({'severity': 'medium', 'disposition': 'open'}, {'severity': 'low', 'disposition': 'accepted'},
                        {'severity': 'unknown'}, None):
            self.assertTrue(self.verify(self.changed_review(0, findings=[finding])), finding)
        accepted = {'severity': 'medium', 'disposition': 'accepted', 'rationale': 'Synthetic accepted risk'}
        self.assertEqual(self.verify(self.changed_review(0, findings=[accepted])), [])

    def test_blocks_malformed_records(self):
        for record in (None, [], {}, 'record'):
            self.assertTrue(self.verify(record))
        for reviews in (None, {}, [None, None], self.record['reviews'] * 2):
            self.assertIn('two independent provider reviews required', self.verify(dict(self.record, reviews=reviews)))
        self.assertIn('one OpenAI and one Anthropic review required', self.verify(self.changed_review(1, role=[])))
        for field in ('version', 'run_id', 'receipt', 'requested_model', 'model', 'requested_effort', 'observed_effort'):
            for value in (None, '', ' ', 7, []):
                with self.subTest(field=field, value=value):
                    self.assertTrue(self.verify(self.changed_review(1, **{field: value})))
        for field in ('run_id', 'receipt'):
            self.assertIn('anthropic: missing verified ' + field,
                          self.verify(self.changed_review(1, **{field: ' padded'})))
        self.assertIn('anthropic: missing findings', self.verify(self.changed_review(1, findings=None)))
        with self.assertRaises(ValueError):
            unique_object([('approved', False), ('approved', True)])

    def test_blocks_missing_or_stale_guidance_evidence(self):
        for field, value in (('provider', 'other'), ('snapshot', 'b' * 64), ('receipt', ''), ('status', 'failed'),
                             ('revision', 'main'), ('preflight_verified', False), ('actions', ['edit', 'stop'])):
            with self.subTest(field=field):
                record = copy.deepcopy(self.record)
                record['plugins']['security_guidance'][field] = value
                self.assertTrue(any('security_guidance' in problem for problem in self.verify(record)))
        for plugins in (None, {}):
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
        guidance['hooks']['stop']['receipt'] = 'anthropic-receipt'
        self.assertIn('distinct run and receipt evidence required', self.verify(self.record, actions=actions))
        del guidance['hooks']['stop']
        self.assertIn('security_guidance: missing applicable hook reports', self.verify(self.record, actions=actions))

    def test_edit_requires_stop_and_hooks_do_not_replace_anthropic_review(self):
        self.add_hooks(['edit'])
        self.assertIn('security_guidance: edited candidate requires completed Stop review',
                      self.verify(self.record, actions=['edit']))
        self.add_hooks(['edit', 'stop'])
        self.record['reviews'].pop()
        self.assertIn('two independent provider reviews required', self.verify(self.record, actions=['edit', 'stop']))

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
            self.assertNotEqual(run(valid, flags=('-B',)).returncode, 0)
            self.assertIn('packet digest mismatch', run(valid, snapshot='b' * 64).stdout)
            duplicate = run(valid.replace('{', '{"schema": 2, ', 1))
            self.assertEqual(duplicate.returncode, 1)
            self.assertIn('unreadable receipt', duplicate.stdout)


if __name__ == '__main__':
    unittest.main()
