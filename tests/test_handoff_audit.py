import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location('handoff_audit', Path(__file__).resolve().parents[1]/'scripts/handoff_audit.py')
a = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(a)


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        task = self.root/'TASK.md'; task.write_text('bounded task')
        self.policy = dict(session_id='owned', cwd=str(self.root), transcript=str(self.root/'session.jsonl'),
            model='fable', task=str(task), task_sha256=a.hashlib.sha256(task.read_bytes()).hexdigest(),
            ack='HELM_ACK unique digest\noutput.py', skills=['ce-work'], skill_args='mode:return-to-caller task',
            read_files=[str(task)], read_roots=[], write_files=[str(self.root/'output.py')],
            commands=['python3 -B -m unittest'], audit_log=str(self.root/'audit.jsonl'), release_receipt=str(self.root/'release.json'))

    def event(self, tool='Bash', data=None):
        return dict(session_id='owned', cwd=str(self.root), transcript_path=self.policy['transcript'],
                    hook_event_name='PreToolUse', tool_name=tool, tool_input=data or {'command':self.policy['commands'][0]})

    def test_receipt_turn_denies_later_context_read(self):
        context = self.root / "context.md"
        context.write_text("synthetic context")
        self.policy["read_files"].append(str(context))
        self.assertEqual(a.decision(self.policy, self.event("Read", {"file_path": str(context)})),
                         "ack_required_after_task_read")
        self.assertIsNone(a.decision(self.policy, self.event("Read", {"file_path": self.policy["task"]})))

    def rows(self, ack=True, skill=True, read_error=False, role='assistant', session='owned', completed=True):
        def row(t, content): return dict(type=t, sessionId=session, message=dict(model='fable',content=content))
        result=[row('assistant',[dict(type='tool_use',id='read',name='Read',input={'file_path':self.policy['task']})]),
                row('user',[dict(type='tool_result',tool_use_id='read',is_error=read_error,content='task')])]
        if ack:
            entry=row(role,[dict(type='text',text=self.policy['ack'])]);entry['uuid']='ack-1';entry['message']['stop_reason']='end_turn' if completed else 'tool_use';result.append(entry)
        if skill: result += [row('assistant',[dict(type='tool_use',id='skill',name='Skill',input={'skill':'ce-work','args':self.policy['skill_args']})]),row('user',[dict(type='tool_result',tool_use_id='skill',content='loaded')])]
        return result

    def journal(self, release=True, **kw):
        Path(self.policy['transcript']).write_text('\n'.join(json.dumps(x) for x in self.rows(**kw))+'\n')
        if release:
            try:a.release_work(self.policy)
            except (ValueError,FileExistsError):pass

    def test_ack_blocks_commands_and_writes_before_successful_read(self):
        for kw in ({'ack':False},{'read_error':True},{'role':'user'},{'role':'api-request-blob'},{'session':'other'}):
            self.journal(**kw)
            for e in (self.event(),self.event('Write',{'file_path':self.policy['write_files'][0]})):
                self.assertEqual(a.decision(self.policy,e),'ack_required_after_task_read')

    def test_ack_before_task_read_does_not_count(self):
        rows=self.rows(); rows.insert(0,rows.pop(2))
        Path(self.policy['transcript']).write_text('\n'.join(json.dumps(x) for x in rows))
        self.assertEqual(a.decision(self.policy,self.event()),'ack_required_after_task_read')

    def test_native_skill_must_complete_before_mutation(self):
        self.journal(skill=False)
        self.assertEqual(a.decision(self.policy,self.event()),'native_skill_required')

    def test_recorded_skill_args_must_match(self):
        for value in (None, 'wrong task'):
            self.journal()
            rows=self.rows()
            rows[-2]['message']['content'][0]['input']['args']=value
            Path(self.policy['transcript']).write_text('\n'.join(json.dumps(x) for x in rows))
            self.assertEqual(a.decision(self.policy,self.event()),'native_skill_required')

    def test_ack_alone_does_not_release_skill_or_work(self):
        self.journal(release=False)
        for event in (self.event('Skill',{'skill':'ce-work','args':self.policy['skill_args']}),self.event()):
            self.assertEqual(a.decision(self.policy,event),'work_release_required')
        with self.assertRaisesRegex(ValueError,'work_release_required'):a.start_prompt(self.policy)

    def test_quoted_prefixed_or_fenced_ack_is_not_exact(self):
        for text in ('Not acknowledged: '+self.policy['ack'], '```\n'+self.policy['ack']+'\n```', '> '+self.policy['ack'],self.policy['ack']+' extra'):
            rows=self.rows();rows[2]['message']['content'][0]['text']=text
            Path(self.policy['transcript']).write_text('\n'.join(json.dumps(x) for x in rows))
            with self.assertRaisesRegex(ValueError,'completed_ack_required'):a.release_work(self.policy)

    def test_only_completed_ack_can_be_sealed(self):
        self.journal(release=False,completed=False)
        with self.assertRaisesRegex(ValueError,'completed_ack_required'):a.release_work(self.policy)

    def test_host_seal_unlocks_separate_start_and_cannot_be_replaced(self):
        self.journal(release=False)
        receipt=a.release_work(self.policy)
        self.assertEqual(receipt['ack_uuid'],'ack-1')
        self.assertIn('Now invoke Skill',a.start_prompt(self.policy))
        with self.assertRaises(FileExistsError):a.release_work(self.policy)
        for field in ('session_id','task_sha256','ack_uuid'):
            bad=dict(receipt);bad[field]='different'
            Path(self.policy['release_receipt']).write_text(json.dumps(bad))
            self.assertEqual(a.decision(self.policy,self.event()),'work_release_required')

    def test_second_supervisor_cannot_send_after_a_lost_receipt(self):
        self.policy["dispatch"] = {"task_id": "DEMO-001", "recipient": "worker"}
        path = self.root / "policy.json"
        path.write_text(json.dumps(self.policy))
        cmd = [sys.executable, "-I", "-B", a.__file__, str(path), "--claim", "receipt",
               "--task-id", "DEMO-001", "--recipient", "worker"]
        first = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        second = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        runs = [(*child.communicate(timeout=5), child.returncode) for child in (first, second)]
        self.assertEqual(sorted(run[2] for run in runs), [0, 2])
        self.assertEqual(next(run[0] for run in runs if run[2] == 2), "")
        self.assertIn("receipt only", json.loads(next(run[0] for run in runs if run[2] == 0))["prompt"])
        with self.assertRaisesRegex(ValueError, "work_release_required"):
            a.claim_dispatch(self.policy, "DEMO-001", "worker", "start")

    def test_new_policy_requires_both_claims_before_work(self):
        self.policy["dispatch"] = {"task_id": "DEMO-001", "recipient": "worker"}
        self.journal()
        with self.assertRaisesRegex(ValueError, "receipt_dispatch_mismatch"):
            a.claim_dispatch(self.policy, "DEMO-001", "worker", "start")
        with self.assertRaisesRegex(ValueError, "dispatch_identity_mismatch"):
            a.claim_dispatch(self.policy, "DEMO-001", "different", "receipt")
        receipt = a.claim_dispatch(self.policy, "DEMO-001", "worker", "receipt")
        self.assertEqual(a.decision(self.policy, self.event()), "work_dispatch_required")
        start = a.claim_dispatch(self.policy, "DEMO-001", "worker", "start")
        self.assertEqual(receipt["dispatch_id"], start["dispatch_id"])
        self.assertIsNone(a.decision(self.policy, self.event()))
        with self.assertRaises(FileExistsError):
            a.claim_dispatch(self.policy, "DEMO-001", "worker", "start")
        a._dispatch_path(self.policy, "start").write_text("{}")
        self.assertEqual(a.decision(self.policy, self.event()), "work_dispatch_required")

    def test_exact_commands_only_no_suffix_or_combined_shell(self):
        self.journal()
        self.assertIsNone(a.decision(self.policy,self.event()))
        for cmd in ('ls','python3 -B -m unittest; ls','python3 -B -m unittest\nls','python3 -B -m unittest &','python3 -B -m unittest > stolen'):
            self.assertEqual(a.decision(self.policy,self.event(data={'command':cmd})),'command_outside_scope')

    def test_background_and_other_bash_options_are_denied(self):
        self.journal()
        for extra in ({'run_in_background':True},{'dangerouslyDisableSandbox':True},{'timeout':200000},{'stdin':'x'}):
            self.assertIsNotNone(a.decision(self.policy,self.event(data={'command':self.policy['commands'][0],**extra})))

    def test_tool_and_paths_are_scoped(self):
        self.journal()
        self.assertIsNone(a.decision(self.policy,self.event('Write',{'file_path':self.policy['write_files'][0]})))
        for tool,data in [('Write',{'file_path':str(self.root/'policy.json')}),('Read',{'file_path':str(self.root/'secret')}),('MCP',{}),('Skill',{'skill':'other'})]:
            self.assertIsNotNone(a.decision(self.policy,self.event(tool,data)))

    def test_changed_session_cwd_transcript_and_task_stop(self):
        self.journal()
        for key,value in [('session_id','other'),('cwd','/other'),('transcript_path','/other'),('hook_event_name','Stop')]:
            e=self.event();e[key]=value;self.assertIsNotNone(a.decision(self.policy,e))
        Path(self.policy['task']).write_text('changed')
        self.assertEqual(a.decision(self.policy,self.event()),'task_changed')

    def test_external_symlink_write_is_denied(self):
        self.journal(); Path(self.policy['write_files'][0]).symlink_to(self.root/'secret')
        # Host must pin canonical allowed paths before launch; policy target cannot be a new symlink.
        # Comparing resolved input against unresolved policy prevents a changed policy target.
        self.assertIsNotNone(a.decision(self.policy,self.event('Write',{'file_path':self.policy['write_files'][0]})))

    def test_cli_defers_and_never_grants_permission(self):
        self.journal(); p=self.root/'policy.json';p.write_text(json.dumps(self.policy))
        r=subprocess.run([sys.executable,'-I','-B',str(Path(a.__file__)),str(p)],input=json.dumps(self.event()),text=True,capture_output=True)
        self.assertEqual(r.returncode,0);self.assertEqual(r.stdout,'')
        self.assertEqual(json.loads(Path(self.policy['audit_log']).read_text())['decision'],'defer')

    def test_cli_malformed_policy_blocks(self):
        p=self.root/'bad.json';p.write_text('{}')
        r=subprocess.run([sys.executable,'-I','-B',str(Path(a.__file__)),str(p)],input='{}',text=True,capture_output=True)
        self.assertEqual(json.loads(r.stdout)['hookSpecificOutput']['permissionDecision'],'deny')

    IDENTITY = ("--task-id", "DEMO-001", "--recipient", "worker")

    def cli(self, *args, flags=("-I", "-B"), stdin=""):
        path = self.root / "policy.json"
        path.write_text(json.dumps(self.policy))
        return subprocess.run([sys.executable, *flags, a.__file__, str(path), *args],
                              input=stdin, text=True, capture_output=True, timeout=30)

    def test_cli_release_seals_once_between_the_two_sends(self):
        self.policy["dispatch"] = {"task_id": "DEMO-001", "recipient": "worker"}
        receipt = self.cli("--claim", "receipt", *self.IDENTITY)
        self.assertEqual(receipt.returncode, 0, receipt.stderr)
        self.assertEqual(self.cli("--claim", "start", *self.IDENTITY).returncode, 2)

        self.journal(release=False)
        release = self.cli("--release")
        self.assertEqual(release.returncode, 0, release.stderr)
        self.assertEqual(json.loads(release.stdout),
                         {"session_id": "owned", "task_sha256": self.policy["task_sha256"], "ack_uuid": "ack-1"})
        sealed = Path(self.policy["release_receipt"]).read_bytes()
        self.assertEqual(json.loads(sealed), json.loads(release.stdout))
        duplicate = self.cli("--release")
        self.assertEqual((duplicate.returncode, duplicate.stdout), (2, ""))
        self.assertEqual(Path(self.policy["release_receipt"]).read_bytes(), sealed)

        start = self.cli("--claim", "start", *self.IDENTITY)
        self.assertEqual(start.returncode, 0, start.stderr)
        self.assertIn("Now invoke Skill", json.loads(start.stdout)["prompt"])
        self.assertEqual(json.loads(start.stdout)["dispatch_id"], json.loads(receipt.stdout)["dispatch_id"])
        self.assertEqual(self.cli("--claim", "start", *self.IDENTITY).returncode, 2)
        hook = self.cli(stdin=json.dumps(self.event()))
        self.assertEqual((hook.returncode, hook.stdout), (0, ""))

    def test_cli_release_rejects_invalid_evidence_without_a_receipt(self):
        policy, sealed = self.policy, Path(self.policy["release_receipt"])
        with self.subTest("incomplete acknowledgment"):
            self.journal(release=False, completed=False)
            self.assertEqual(self.cli("--release").returncode, 2)
            self.assertFalse(sealed.exists())
        self.journal(release=False)
        with self.subTest("malformed policy"):
            self.policy = {}
            self.assertEqual(self.cli("--release").returncode, 2)
            self.assertFalse(sealed.exists())
        self.policy = policy
        with self.subTest("changed task"):
            Path(policy["task"]).write_text("changed")
            result = self.cli("--release")
            self.assertEqual((result.returncode, result.stdout), (2, ""))
            self.assertFalse(sealed.exists())

    def test_cli_rejects_mixed_host_actions_without_evidence_changes(self):
        self.policy["dispatch"] = {"task_id": "DEMO-001", "recipient": "worker"}
        self.journal(release=False)
        for args in (("--release", "--claim", "receipt", *self.IDENTITY),
                     ("--claim", "start", "--release", *self.IDENTITY),
                     ("--release", *self.IDENTITY),
                     ("--release", "--claim", "receipt"),
                     ("--claim", "start", "--release")):
            with self.subTest(args=args):
                result = self.cli(*args)
                self.assertEqual((result.returncode, result.stdout), (2, ""))
                self.assertEqual(list(self.root.glob("release.json*")), [])

    def test_cli_requires_isolated_python_for_every_action(self):
        self.policy["dispatch"] = {"task_id": "DEMO-001", "recipient": "worker"}
        self.journal(release=False)
        for args in ((), ("--release",), ("--claim", "receipt", *self.IDENTITY)):
            with self.subTest(args=args):
                result = self.cli(*args, flags=(), stdin=json.dumps(self.event()))
                self.assertEqual((result.returncode, result.stdout), (2, ""))
                self.assertEqual(list(self.root.glob("release.json*")), [])
                self.assertFalse(Path(self.policy["audit_log"]).exists())

    def test_evidence_cannot_be_overwritten_by_stale_process(self):
        p=self.root/'cleanup.json';a.write_once(p,{'descendants':[42]})
        with self.assertRaises(FileExistsError):a.write_once(p,{'phase':'closed'})
        self.assertEqual(json.loads(p.read_text()),{'descendants':[42]})

    def test_audit_log_is_append_only_without_command_content(self):
        e=self.event();a.audit(self.policy,e,'command_outside_scope');a.audit(self.policy,e,None)
        lines=Path(self.policy['audit_log']).read_text().splitlines();self.assertEqual(len(lines),2)
        self.assertNotIn(self.policy['commands'][0],'\n'.join(lines))

if __name__ == '__main__':unittest.main()
