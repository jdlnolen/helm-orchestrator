"""Optional local Folder Agent receipt client for Helm plan/review boundaries."""

import sys

# Check before any file-backed import: a direct launch without -I puts the script
# directory and inherited Python settings on the import path.
if __name__ == "__main__" and not sys.flags.isolated:
    raise SystemExit(
        "managed_recall.py requires isolated startup: "
        "run it with an absolute trusted Python and -I -B"
    )

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
import signal
from pathlib import Path
import re
import subprocess
import stat
import tempfile
import time
import uuid

LIMIT = 8
TIMEOUT = 120
MAX_WORK_BYTES = 8192
MAX_OUTPUT_BYTES = 262144
CLOCK_TOLERANCE = timedelta(seconds=5)
# Folder Agent's supported CLI takes --work. Adapt the bounded stdin context to
# that interface inside the isolated child interpreter without putting it in
# either process's operating-system argument list.
HELPER_ENTRY = """
import hashlib, pathlib, runpy, sys
helper = pathlib.Path(sys.argv[1])
if hashlib.sha256(helper.read_bytes()).hexdigest() != sys.argv[2]:
    raise SystemExit(2)
action = sys.argv[3]
arguments = sys.argv[4:]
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
    if process.returncode is not None:
        return
    try:
        os.killpg(process.pid, sig)
    except ProcessLookupError:
        pass


def _run(command, input_text=None):
    # File-backed output prevents a child holding an inherited pipe from keeping
    # communicate() open indefinitely. Read at most the approved contract bound.
    with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as errors:
        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE if input_text is not None else subprocess.DEVNULL,
            stdout=output,
            stderr=errors,
            text=True,
            start_new_session=True,
        )
        try:
            process.communicate(input=input_text, timeout=TIMEOUT)
        except BaseException:
            # Keep the leader unreaped until both group signals are sent. A
            # descendant may outlive a leader that exits during graceful stop.
            if process.returncode is None:
                _stop_process(process, signal.SIGTERM)
                time.sleep(0.1)
                _stop_process(process, signal.SIGKILL)
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pass
            finally:
                if process.stdin is not None:
                    process.stdin.close()
            raise
        output.seek(0)
        data = output.read(MAX_OUTPUT_BYTES + 1)
        if len(data) > MAX_OUTPUT_BYTES:
            raise ValueError("Managed response exceeds bounded contract")
        return subprocess.CompletedProcess(
            command, process.returncode, data.decode("utf-8"), ""
        )


def _dependency(path, project, expected_version, expected_sha256):
    if (
        path is None
        or not isinstance(expected_version, str)
        or not isinstance(expected_sha256, str)
        or re.fullmatch(r"[0-9a-f]{64}", expected_sha256) is None
    ):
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
    if root.is_relative_to(project) or project.is_relative_to(root):
        return None
    for component in (helper, *helper.parents[:4]):
        info = component.stat()
        if info.st_mode & (stat.S_IWGRP | stat.S_IWOTH) or info.st_uid not in (
            0,
            os.getuid(),
        ):
            return None
    if hashlib.sha256(helper.read_bytes()).hexdigest() != expected_sha256:
        return None
    for relative in (
        ".codex-plugin/plugin.json",
        ".claude-plugin/plugin.json",
        "plugin.json",
    ):
        manifest = root / relative
        if manifest.is_file() and not manifest.is_symlink():
            data = json.loads(manifest.read_text())
            if (
                data.get("name") == "folder-agent"
                and data.get("version") == expected_version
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


def _receipt_response(value, project, receipt_id, started_at):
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
        or type(receipt.get("withheld")) is not int
        or type(receipt.get("applicable")) is not int
        or receipt["withheld"] != value["withheld"]
        or receipt["applicable"] != value["applicable"]
        or receipt.get("status") != ("partial" if value["withheld"] else "complete")
    ):
        raise ValueError("Unverified receipt contract")
    verified_at = datetime.fromisoformat(value["verified_at"].replace("Z", "+00:00"))
    created_at = datetime.fromisoformat(receipt["created_at"].replace("Z", "+00:00"))
    if (
        verified_at < created_at
        or verified_at < started_at - CLOCK_TOLERANCE
        or verified_at > datetime.now(timezone.utc) + CLOCK_TOLERANCE
    ):
        raise ValueError("Receipt verification time is outside this invocation")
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
            or len(rule["title"].encode()) > 1024
            or len(rule["guidance"].encode()) > 8192
            or len(rule["citation"].encode()) > 1024
            or not isinstance(rule.get("applies_when"), list)
            or len(rule["applies_when"]) > 25
            or not all(
                isinstance(item, str) and len(item.encode()) <= 2048
                for item in rule["applies_when"]
            )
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
        "status": "partial"
        if value["withheld"] or value["applicable"] > len(selected)
        else "available",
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
        or not isinstance(value.get("cited"), list)
        or any(
            not isinstance(pair, list) or len(pair) != 2 or type(pair[1]) is not int
            for pair in value["cited"]
        )
        or value["cited"] != cited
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
        if os.name != "posix":
            return unavailable("unsupported-local-process-boundary")
        project = args.project.expanduser().absolute()
        if (
            project != project.resolve(strict=True)
            or not project.is_dir()
            or not _uuid(args.receipt_id)
        ):
            return unavailable("invalid-scope-or-receipt")
        helper = _dependency(
            args.helper, project, args.helper_version, args.helper_sha256
        )
        if helper is None:
            return unavailable("dependency-unavailable")
        command = [
            sys.executable,
            "-I",
            "-B",
            "-c",
            HELPER_ENTRY,
            str(helper),
            args.helper_sha256,
            args.action,
            "auto-compound",
        ]
        context = None
        if args.state_dir is not None:
            state = args.state_dir.expanduser()
            if (
                not state.is_absolute()
                or state != state.resolve(strict=True)
                or not state.is_dir()
                or state.is_relative_to(project)
                or project.is_relative_to(state)
            ):
                return unavailable("invalid-state-directory")
            command += ["--state-dir", str(state)]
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
            if (
                args.outcome not in OUTCOMES
                or (args.outcome in {"applied", "correction-needed"} and not cited)
                or (args.outcome == "not-applicable" and cited)
            ):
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
        started_at = datetime.now(timezone.utc)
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
            response = _receipt_response(value, project, args.receipt_id, started_at)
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
    parser.add_argument("--helper-version")
    parser.add_argument("--helper-sha256")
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
