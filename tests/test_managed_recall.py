"""Synthetic local Folder Agent contract tests; no provider or real state."""

from argparse import Namespace
import json
import hashlib
import os
import time
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import uuid
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import managed_recall as mr

FAKE_HELPER = """import argparse, hashlib, json, pathlib, sys
from datetime import datetime, timezone, timedelta
args = sys.argv[2:]
if args[0] == "--state-dir":
    args = args[2:]
action = args[0]
log = pathlib.Path(__file__).with_name("calls.jsonl")
with log.open("a") as stream:
    stream.write(json.dumps({"action": action}) + "\\n")
parser = argparse.ArgumentParser()
parser.add_argument("--project")
if action == "recall":
    parser.add_argument("--work")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--receipt-id")
else:
    parser.add_argument("receipt_id")
    parser.add_argument("--cited", action="append", default=[])
    parser.add_argument("--outcome")
a = parser.parse_args(args[1:])
now = datetime.now(timezone.utc).isoformat()
if action == "recall":
    assert a.limit == 8
    ref={"id":"a"*32,"version":3,"status":"working-rule","evidence_digest":"b"*64,"citation":"(synthetic lesson)"}
    matches = "none" not in a.work
    rules=[dict(ref,title="Verify the result",guidance="Check the synthetic output",applies_when=["synthetic planning"]) ] if matches else []
    withheld=int("partial" in a.work)
    receipt={"schema":1,"receipt_id":a.receipt_id,"project_key":hashlib.sha256(a.project.encode()).hexdigest(),"rules":[ref] if matches else [],"withheld":withheld,"applicable":len(rules),"status":"partial" if withheld else "complete","created_at":now}
    if "mismatch" in a.work:
        receipt["project_key"] = "wrong"
    if "bad-version" in a.work:
        rules[0]["version"] = 4
    if "bad-schema" in a.work:
        receipt["schema"] = 2
    if "bad-count" in a.work:
        receipt["applicable"] = True
    if "stale" in a.work:
        now=(datetime.now(timezone.utc)-timedelta(minutes=1)).isoformat()
        receipt["created_at"]=now
    if "oversized" in a.work:
        rules[0]["guidance"]="x"*8193
    if "truncated" in a.work:
        rules=[dict(rules[0],id=f"{i:032x}") for i in range(8)]
        receipt["rules"]=[{key:r[key] for key in ("id","version","status","evidence_digest","citation")} for r in rules]
        receipt["applicable"]=9
    if "conflict" in a.work:
        print(json.dumps({"code":"receipt_conflict","error":"private provider text"})); sys.exit(1)
    print(json.dumps({"receipt":receipt,"rules":rules,"withheld":withheld,"applicable":receipt["applicable"] if "truncated" in a.work else len(rules),"verified_at":now}))
else:
    print(json.dumps({"schema":1,"receipt_id":a.receipt_id,"cited":[[v.split(":")[0],int(v.split(":")[1])] for v in a.cited],"outcome":a.outcome,"reported_at":now}))
"""


class ManagedRecallTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        self.project = base / "project"
        self.project.mkdir()
        plugin = base / "folder-agent"
        self.helper = plugin / "skills/folder-agent/scripts/folder_agent.py"
        self.helper.parent.mkdir(parents=True)
        self.helper.write_text(FAKE_HELPER)
        (plugin / "plugin.json").write_text(
            json.dumps({"name": "folder-agent", "version": "0.1.5"})
        )
        self.log = self.helper.with_name("calls.jsonl")

    def args(self, boundary="plan", action="recall", **updates):
        values = dict(
            helper=self.helper,
            helper_version="0.1.5",
            helper_sha256=hashlib.sha256(self.helper.read_bytes()).hexdigest(),
            project=self.project,
            receipt_id=str(uuid.uuid4()),
            boundary=boundary,
            state_dir=None,
            action=action,
            work="synthetic verify",
            cited=[],
            outcome="not-applicable",
        )
        values.update(updates)
        return Namespace(**values)

    def calls(self):
        return (
            [json.loads(line)["action"] for line in self.log.read_text().splitlines()]
            if self.log.exists()
            else []
        )

    def test_plan_and_review_recall_and_only_actual_citations(self):
        plan = self.args("plan")
        result = mr.execute(plan)
        self.assertEqual(result["status"], "available")
        self.assertEqual(result["boundary"], "plan")
        (rule,) = result["rules"]
        report = self.args(
            "plan",
            "report",
            receipt_id=plan.receipt_id,
            cited=[f"{rule['id']}:{rule['version']}"],
            outcome="applied",
        )
        self.assertEqual(mr.execute(report)["cited"], [["a" * 32, 3]])
        review = self.args("review", work="synthetic irrelevant lexical match")
        self.assertEqual(len(mr.execute(review)["rules"]), 1)
        unused = self.args("review", "report", receipt_id=review.receipt_id)
        self.assertEqual(mr.execute(unused)["cited"], [])
        self.assertEqual(
            self.calls(), ["recall", "report-recall", "recall", "report-recall"]
        )

    def test_dependency_optional_and_structured_failure(self):
        disabled = self.args(helper=None)
        self.assertEqual(mr.execute(disabled)["status"], "unavailable")
        self.assertEqual(self.calls(), [])
        for work in (
            "synthetic mismatch",
            "synthetic bad-version",
            "synthetic bad-schema",
            "synthetic bad-count",
            "synthetic stale",
            "synthetic oversized",
        ):
            result = mr.execute(self.args(work=work))
            self.assertEqual(result["status"], "unavailable")
            self.assertNotIn("rules", result)
        result = mr.execute(self.args(work="synthetic conflict"))
        self.assertEqual(result["reason"], "receipt_conflict")
        self.assertNotIn("private provider text", json.dumps(result))
        with patch(
            "managed_recall._run",
            side_effect=mr.subprocess.TimeoutExpired([], 120),
        ):
            self.assertEqual(mr.execute(self.args())["reason"], "source-timeout")

    def test_partial_no_match_and_retry_preserve_boundary_uuid(self):
        request = self.args(work="partial")
        first = mr.execute(request)
        retry = mr.execute(request)
        self.assertEqual(
            {k: v for k, v in first.items() if k != "verified_at"},
            {k: v for k, v in retry.items() if k != "verified_at"},
        )
        self.assertEqual(first["withheld"], 1)
        self.assertEqual(first["status"], "partial")
        self.assertEqual(first["receipt_id"], request.receipt_id)
        truncated = mr.execute(self.args(work="synthetic truncated"))
        self.assertEqual(truncated["status"], "partial")
        self.assertEqual(len(truncated["rules"]), 8)
        self.assertEqual(truncated["applicable"], 9)
        empty = self.args("review", work="none")
        self.assertEqual(mr.execute(empty)["rules"], [])
        report = self.args("review", "report", receipt_id=empty.receipt_id)
        self.assertEqual(mr.execute(report)["outcome"], "not-applicable")

    @unittest.skipUnless(os.name == "posix", "POSIX task-owned process group")
    def test_timeout_reaps_helper_child_group(self):
        child_marker = self.helper.with_name("child-finished")
        started_marker = self.helper.with_name("child-started")
        self.helper.write_text(
            "import pathlib, subprocess, sys, time\n"
            + "subprocess.Popen([sys.executable, '-c', "
            + repr(
                "import pathlib,time,signal; signal.signal(signal.SIGTERM,signal.SIG_IGN); pathlib.Path("
                + repr(str(started_marker))
                + ").touch(); time.sleep(2); pathlib.Path("
                + repr(str(child_marker))
                + ").touch()"
            )
            + "])\ntime.sleep(10)\n"
        )
        with patch("managed_recall.TIMEOUT", 1.0):
            result = mr.execute(self.args())
        self.assertEqual(result["reason"], "source-timeout")
        self.assertTrue(started_marker.exists())
        time.sleep(1.3)
        self.assertFalse(child_marker.exists())

    def test_work_context_is_sent_via_stdin_not_process_arguments(self):
        request = self.args(work="synthetic-context-canary")
        original = mr._run
        calls = []

        def observe(command, input_text=None):
            calls.append((command, input_text))
            return original(command, input_text)

        with patch("managed_recall._run", side_effect=observe):
            self.assertEqual(mr.execute(request)["status"], "available")
        command, context = calls[0]
        self.assertNotIn(request.work, " ".join(command))
        self.assertEqual(request.work, context)

    def test_invalid_report_outcome_and_numeric_coercion_fail_closed(self):
        for outcome, cited in (
            ("applied", []),
            ("correction-needed", []),
            ("not-applicable", ["a" * 32 + ":3"]),
        ):
            result = mr.execute(
                self.args(action="report", outcome=outcome, cited=cited)
            )
            self.assertEqual(result["reason"], "invalid-citation")
        self.assertEqual(self.calls(), [])
        rid = str(uuid.uuid4())
        for coerced in (True, 3.0):
            response = {
                "schema": 1,
                "receipt_id": rid,
                "outcome": "applied",
                "cited": [["a" * 32, coerced]],
                "reported_at": "2026-01-01T00:00:00+00:00",
            }
            with self.assertRaises(ValueError):
                mr._report_response(response, rid, [["a" * 32, 3]], "applied")

    def test_unverified_helper_identity_and_project_local_state_fail_before_spawn(self):
        for updates in (
            {"helper_sha256": "0" * 64},
            {"helper_version": "0.0.0"},
            {"state_dir": self.project},
        ):
            self.assertEqual(mr.execute(self.args(**updates))["status"], "unavailable")
        fake_root = self.project / "lookalike"
        fake = fake_root / "skills/folder-agent/scripts/folder_agent.py"
        fake.parent.mkdir(parents=True)
        fake.write_text(FAKE_HELPER)
        (fake_root / "plugin.json").write_text(
            json.dumps({"name": "folder-agent", "version": "0.1.5"})
        )
        response = mr.execute(
            self.args(
                helper=fake, helper_sha256=hashlib.sha256(fake.read_bytes()).hexdigest()
            )
        )
        self.assertEqual(response["reason"], "dependency-unavailable")
        self.assertFalse(fake.with_name("calls.jsonl").exists())
        self.assertEqual(self.calls(), [])

    def test_invalid_project_and_dependency_fail_before_spawn(self):
        wrong = self.helper.with_name("unverified.py")
        wrong.write_text(FAKE_HELPER)
        self.assertEqual(mr.execute(self.args(helper=wrong))["status"], "unavailable")
        self.assertEqual(
            mr.execute(self.args(project=self.project / "missing"))["status"],
            "unavailable",
        )
        self.assertEqual(self.calls(), [])


class ManagedRecallLaunchTests(unittest.TestCase):
    def launch(self, *flags):
        return subprocess.run(
            [sys.executable, *flags, str(Path(mr.__file__).resolve()), "--help"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def test_non_isolated_cli_launch_is_refused_before_imports(self):
        # The interpreter's import trace shows whether the refusal came first.
        result = self.launch("-B", "-X", "importtime")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("-I -B", result.stderr)
        self.assertNotIn("argparse", result.stderr)

    def test_isolated_cli_help_succeeds(self):
        result = self.launch("-I", "-B")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--receipt-id", result.stdout)


if __name__ == "__main__":
    unittest.main()
