"""Optional local Folder Agent receipt client for Helm plan/review boundaries."""

import argparse
from datetime import datetime
import hashlib
import json
import os
import signal
from pathlib import Path
import re
import subprocess
import sys
import uuid

LIMIT = 8
TIMEOUT = 120
MAX_WORK_BYTES = 8192
# Folder Agent's supported CLI takes --work. Adapt the bounded stdin context to
# that interface inside the isolated child interpreter without putting it in
# either process's operating-system argument list.
HELPER_ENTRY = """
import pathlib, runpy, sys
helper = pathlib.Path(sys.argv[1])
action = sys.argv[2]
arguments = sys.argv[3:]
if action == 'recall':
    context = sys.stdin.read(8193)
    if len(context.encode()) > 8192:
        raise SystemExit(2)
    arguments += ['--work', context]
sys.argv = [str(helper), *arguments]
sys.path.insert(0, str(helper.parent))
runpy.run_path(str(helper), run_name='__main__')
"""
OUTCOMES = ("applied", "correction-needed", "not-applicable", "unknown")
STANDINGS = {"working-rule", "settled"}
ERROR_CODES = {
    "invalid_receipt",
    "receipt_unknown",
    "outside_project",
    "invalid_outcome",
    "invalid_citation",
    "report_conflict",
    "receipt_conflict",
}
RULE_KEYS = ("id", "version", "status", "evidence_digest", "citation")


def _stop_process(process, sig):
    try:
        if os.name == "posix":
            os.killpg(process.pid, sig)
        elif process.poll() is None:
            process.kill()
    except ProcessLookupError:
        pass


def _run(command, input_text=None):
    # The verified helper may start a native local history process. Keep its
    # descendants in the task-owned process group and retire that group on timeout.
    process = subprocess.Popen(
        command,
        stdin=subprocess.PIPE if input_text is not None else subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=os.name == "posix",
    )
    try:
        stdout, stderr = process.communicate(input=input_text, timeout=TIMEOUT)
    except (subprocess.TimeoutExpired, KeyboardInterrupt):
        _stop_process(process, signal.SIGTERM)
        try:
            process.communicate(timeout=2)
        except subprocess.TimeoutExpired:
            _stop_process(process, getattr(signal, "SIGKILL", signal.SIGTERM))
            process.communicate()
        raise
    return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)


def _dependency(path):
    if path is None:
        return None
    helper = path.expanduser().resolve(strict=True)
    if not helper.is_file() or helper.parts[-4:] != (
        "skills",
        "folder-agent",
        "scripts",
        "folder_agent.py",
    ):
        return None
    root = helper.parents[3]
    for relative in (
        ".codex-plugin/plugin.json",
        ".claude-plugin/plugin.json",
        "plugin.json",
    ):
        manifest = root / relative
        if (
            manifest.is_file()
            and json.loads(manifest.read_text()).get("name") == "folder-agent"
        ):
            return helper
    return None


def _uuid(value):
    return isinstance(value, str) and str(uuid.UUID(value)) == value


def _timestamp(value):
    return (
        isinstance(value, str)
        and datetime.fromisoformat(value.replace("Z", "+00:00")).tzinfo is not None
    )


def _reference(rule):
    return (
        isinstance(rule, dict)
        and isinstance(rule.get("id"), str)
        and re.fullmatch(r"[0-9a-f]{32}", rule["id"]) is not None
        and type(rule.get("version")) is int
        and rule["version"] > 0
        and isinstance(rule.get("status"), str)
        and rule["status"] in STANDINGS
        and isinstance(rule.get("evidence_digest"), str)
        and re.fullmatch(r"[0-9a-f]{64}", rule["evidence_digest"]) is not None
        and isinstance(rule.get("citation"), str)
        and bool(rule["citation"].strip())
    )


def _receipt_response(value, project, receipt_id):
    receipt = value.get("receipt")
    rules = value.get("rules")
    if (
        not isinstance(receipt, dict)
        or type(receipt.get("schema")) is not int
        or receipt.get("schema") != 1
        or receipt.get("receipt_id") != receipt_id
        or receipt.get("project_key")
        != hashlib.sha256(str(project).encode()).hexdigest()
        or not _timestamp(value.get("verified_at"))
        or not _timestamp(receipt.get("created_at"))
        or not isinstance(rules, list)
        or len(rules) > LIMIT
        or not isinstance(receipt.get("rules"), list)
        or len(receipt["rules"]) != len(rules)
        or type(value.get("withheld")) is not int
        or value["withheld"] < 0
        or type(value.get("applicable")) is not int
        or len(rules) != min(LIMIT, value["applicable"])
        or receipt.get("withheld") != value["withheld"]
        or receipt.get("applicable") != value["applicable"]
        or receipt.get("status") != ("partial" if value["withheld"] else "complete")
    ):
        raise ValueError("Unverified receipt contract")
    if datetime.fromisoformat(
        value["verified_at"].replace("Z", "+00:00")
    ) < datetime.fromisoformat(receipt["created_at"].replace("Z", "+00:00")):
        raise ValueError("Verification predates receipt")
    selected = []
    for rule, reference in zip(rules, receipt["rules"]):
        if (
            not _reference(rule)
            or not _reference(reference)
            or {key: rule[key] for key in RULE_KEYS}
            != {key: reference[key] for key in RULE_KEYS}
            or not all(
                isinstance(rule.get(key), str) and rule[key].strip()
                for key in ("title", "guidance")
            )
            or not isinstance(rule.get("applies_when"), list)
            or not all(isinstance(item, str) for item in rule["applies_when"])
        ):
            raise ValueError("Unverified rule reference")
        selected.append(
            {
                key: rule[key]
                for key in (*RULE_KEYS, "title", "guidance", "applies_when")
            }
        )
    if len({rule["id"] for rule in selected}) != len(selected):
        raise ValueError("Duplicate lesson reference")
    return {
        "status": "partial" if value["withheld"] else "available",
        "receipt_id": receipt_id,
        "rules": selected,
        "withheld": value["withheld"],
        "applicable": value["applicable"],
        "verified_at": value["verified_at"],
    }


def _report_response(value, receipt_id, cited, outcome):
    if (
        type(value.get("schema")) is not int
        or value.get("schema") != 1
        or value.get("receipt_id") != receipt_id
        or value.get("outcome") != outcome
        or value.get("cited") != cited
        or not _timestamp(value.get("reported_at"))
    ):
        raise ValueError("Unverified usage report")
    return {
        "status": "reported",
        "receipt_id": receipt_id,
        "cited": cited,
        "outcome": outcome,
        "reported_at": value["reported_at"],
    }


def execute(args):
    def unavailable(reason):
        return {"status": "unavailable", "boundary": args.boundary, "reason": reason}

    try:
        helper = _dependency(args.helper)
        if helper is None:
            return unavailable("dependency-unavailable")
        project = args.project.expanduser().absolute()
        if (
            project != project.resolve(strict=True)
            or not project.is_dir()
            or not _uuid(args.receipt_id)
        ):
            return unavailable("invalid-scope-or-receipt")
        command = [
            sys.executable,
            "-I",
            "-B",
            "-c",
            HELPER_ENTRY,
            str(helper),
            args.action,
            "auto-compound",
        ]
        context = None
        if args.state_dir is not None:
            command += ["--state-dir", str(args.state_dir)]
        if args.action == "recall":
            if not args.work.strip() or len(args.work.encode()) > MAX_WORK_BYTES:
                return unavailable("invalid-work-context")
            context = args.work
            command += [
                "recall",
                "--project",
                str(project),
                "--limit",
                str(LIMIT),
                "--receipt-id",
                args.receipt_id,
            ]
        else:
            cited = []
            for item in args.cited:
                lesson, separator, version = item.rpartition(":")
                if (
                    not separator
                    or not re.fullmatch(r"[0-9a-f]{32}", lesson)
                    or int(version) < 1
                ):
                    return unavailable("invalid-citation")
                cited.append([lesson, int(version)])
            cited.sort()
            if len({tuple(item) for item in cited}) != len(cited):
                return unavailable("invalid-citation")
            command += [
                "report-recall",
                "--project",
                str(project),
                args.receipt_id,
                "--outcome",
                args.outcome,
            ]
            for lesson, version in cited:
                command += ["--cited", f"{lesson}:{version}"]
        result = _run(command, context)
        value = json.loads(result.stdout)
        if not isinstance(value, dict):
            return unavailable("invalid-contract")
        if result.returncode:
            code = value.get("code")
            return unavailable(
                code
                if isinstance(code, str) and code in ERROR_CODES
                else "source-unavailable"
            )
        if args.action == "recall":
            response = _receipt_response(value, project, args.receipt_id)
        else:
            response = _report_response(value, args.receipt_id, cited, args.outcome)
        return {"boundary": args.boundary, **response}
    except subprocess.TimeoutExpired:
        return unavailable("source-timeout")
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        return unavailable("dependency-or-contract-unavailable")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--helper", type=Path)
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--boundary", required=True, choices=("plan", "review"))
    parser.add_argument("--receipt-id", required=True)
    parser.add_argument("--state-dir", type=Path)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("recall", help="Read the bounded work context from stdin")
    report = sub.add_parser("report")
    report.add_argument("--cited", action="append", default=[])
    report.add_argument("--outcome", choices=OUTCOMES, required=True)
    args = parser.parse_args()
    if args.action == "recall":
        args.work = sys.stdin.read(MAX_WORK_BYTES + 1)
    print(json.dumps(execute(args), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
