"""Synthetic local Folder Agent contract tests; no provider or real state."""

from argparse import Namespace
import json
import os
import time
from pathlib import Path
import sys
import tempfile
import unittest
import uuid
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import managed_recall as mr

FAKE_HELPER = """import argparse, hashlib, json, pathlib, sys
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
now = "2026-01-01T00:00:00+00:00"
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
    if "conflict" in a.work:
        print(json.dumps({"code":"receipt_conflict","error":"private provider text"})); sys.exit(1)
    print(json.dumps({"receipt":receipt,"rules":rules,"withheld":withheld,"applicable":len(rules),"verified_at":now}))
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
        (plugin / "plugin.json").write_text(json.dumps({"name": "folder-agent"}))
        self.log = self.helper.with_name("calls.jsonl")

    def args(self, boundary="plan", action="recall", **updates):
        values = dict(
            helper=self.helper,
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
        self.assertEqual(first, retry)
        self.assertEqual(first["withheld"], 1)
        self.assertEqual(first["status"], "partial")
        self.assertEqual(first["receipt_id"], request.receipt_id)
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
                "import pathlib,time; time.sleep(1); pathlib.Path("
                + repr(str(child_marker))
                + ").touch()"
            )
            + "])\npathlib.Path("
            + repr(str(started_marker))
            + ").touch()\ntime.sleep(10)\n"
        )
        with patch("managed_recall.TIMEOUT", 0.4):
            result = mr.execute(self.args())
        self.assertEqual(result["reason"], "source-timeout")
        self.assertTrue(started_marker.exists())
        time.sleep(0.8)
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

    def test_invalid_project_and_dependency_fail_before_spawn(self):
        wrong = self.helper.with_name("unverified.py")
        wrong.write_text(FAKE_HELPER)
        self.assertEqual(mr.execute(self.args(helper=wrong))["status"], "unavailable")
        self.assertEqual(
            mr.execute(self.args(project=self.project / "missing"))["status"],
            "unavailable",
        )
        self.assertEqual(self.calls(), [])


if __name__ == "__main__":
    unittest.main()
