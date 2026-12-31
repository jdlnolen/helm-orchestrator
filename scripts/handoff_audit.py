"""Task-scoped Claude hook checks and immutable host evidence.

A passing check defers to ordinary client permissions. It never grants one.
The host pins the policy outside worker-writable paths and supplies this hook
through --settings, with onFailure=block. This is a tool-call boundary, not an
OS sandbox for arbitrary code inside an approved command.
"""
import sys

if __name__ == "__main__" and not sys.flags.isolated:
    # Exit 2 also blocks the tool call when this runs as a PreToolUse hook.
    sys.stderr.write("Run the handoff audit helper with an absolute Python path and -I -B.\n")
    raise SystemExit(2)

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import time


def write_once(path, value):
    """Keep evidence immutable; a duplicate writer must fail visibly."""
    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def _journal_state(policy):
    """Use only real native messages from this exact session, in file order."""
    pending = {}
    read_ok = ack = skill_ok = False
    receipt = None
    path = Path(policy["transcript"])
    if not path.exists():
        return read_ok, ack, skill_ok, receipt
    if path.stat().st_size > 128 * 1024 * 1024:
        raise ValueError("transcript_cap")
    for line in path.read_text().splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue  # A live final line may still be incomplete.
        if row.get("sessionId") != policy["session_id"]:
            continue
        role = row.get("type")
        message = row.get("message", {})
        if role not in ("user", "assistant"):
            continue
        content = message.get("content", [])
        if not isinstance(content, list):
            continue
        for item in content:
            if role == "assistant" and message.get("model") == policy["model"]:
                if item.get("type") == "tool_use":
                    pending[item["id"]] = (item.get("name"), item.get("input", {}))
                elif item.get("type") == "text" and read_ok:
                    if item.get("text", "").strip() == policy["ack"].strip():
                        ack = True
                        if message.get("stop_reason") == "end_turn" and row.get("uuid"):
                            receipt = {"session_id": policy["session_id"],
                                       "task_sha256": policy["task_sha256"],
                                       "ack_uuid": row["uuid"]}
            elif role == "user" and item.get("type") == "tool_result":
                name, data = pending.get(item.get("tool_use_id"), (None, {}))
                if item.get("is_error"):
                    continue
                if name == "Read" and data.get("file_path") == policy["task"]:
                    read_ok = True
                if (name == "Skill" and data.get("skill") in policy["skills"]
                        and data.get("args") == policy["skill_args"] and ack):
                    skill_ok = True
    return read_ok, ack, skill_ok, receipt


def journal_state(policy):
    return _journal_state(policy)[:3]


def _release_valid(policy, receipt):
    if receipt is None:
        return False
    try:
        return json.loads(Path(policy["release_receipt"]).read_text()) == receipt
    except (OSError, ValueError, KeyError):
        return False


def release_work(policy):
    """Host only: seal the completed receipt turn before a start instruction."""
    if hashlib.sha256(Path(policy["task"]).read_bytes()).hexdigest() != policy["task_sha256"]:
        raise ValueError("task_changed")
    read, ack, _, receipt = _journal_state(policy)
    if not read or not ack or receipt is None:
        raise ValueError("completed_ack_required")
    write_once(policy["release_receipt"], receipt)
    return receipt


def receipt_prompt(policy):
    return (f"This turn is receipt only. Use Read on {policy['task']}. "
            "Do not invoke Skill, Bash, Write or Edit, and do not execute task steps yet. "
            "After Read, emit exactly the following plain text, then END YOUR TURN. "
            "Wait for a separate host start instruction. Do not start work on your own.\n"
            + policy["ack"])


def start_prompt(policy):
    if hashlib.sha256(Path(policy["task"]).read_bytes()).hexdigest() != policy["task_sha256"]:
        raise ValueError("task_changed")
    if not _release_valid(policy, _journal_state(policy)[3]):
        raise ValueError("work_release_required")
    return ("The host verified your completed receipt turn and sealed the work release. "
            f"Now invoke Skill {policy['skills'][0]} with exact args {policy['skill_args']}. "
            "Execute only the original task, its exact commands and declared probe. "
            "Keep the original digest, deadline and scope. Do not repeat the acknowledgment.")


def _dispatch_identity(policy, task_id, recipient):
    if not task_id.strip() or not recipient.strip():
        raise ValueError("dispatch_identity_required")
    identity = json.dumps([task_id, policy["task_sha256"], recipient], separators=(",", ":"))
    return {
        "dispatch_id": hashlib.sha256(identity.encode()).hexdigest(),
        "session_id": policy["session_id"],
    }


def _dispatch_path(policy, phase):
    release = Path(policy["release_receipt"])
    return release.with_name(release.name + f".{phase}-send.json")


def _dispatch_matches(policy, phase, claim):
    try:
        return json.loads(_dispatch_path(policy, phase).read_text()) == claim
    except (OSError, ValueError):
        return False


def claim_dispatch(policy, task_id, recipient, phase):
    """Host only. Reserve one send before calling a non-idempotent transport."""
    identity = {"task_id": task_id, "recipient": recipient}
    if policy["dispatch"] != identity:
        raise ValueError("dispatch_identity_mismatch")
    task_hash = hashlib.sha256(Path(policy["task"]).read_bytes()).hexdigest()
    if task_hash != policy["task_sha256"]:
        raise ValueError("task_changed")
    claim = _dispatch_identity(policy, **identity)
    if phase == "receipt":
        prompt = receipt_prompt(policy)
    elif phase == "start":
        prompt = start_prompt(policy)
        if not _dispatch_matches(policy, "receipt", claim):
            raise ValueError("receipt_dispatch_mismatch")
    else:
        raise ValueError("invalid_dispatch_phase")
    write_once(_dispatch_path(policy, phase), claim)
    return {"dispatch_id": claim["dispatch_id"], "phase": phase, "prompt": prompt}


def decision(policy, event):
    """Return a denial reason, or None to keep the normal permission flow."""
    if event.get("session_id") != policy["session_id"]:
        return "session_mismatch"
    if event.get("hook_event_name") != "PreToolUse":
        return "event_mismatch"
    if event.get("cwd") != policy["cwd"]:
        return "workspace_mismatch"
    if event.get("transcript_path") != policy["transcript"]:
        return "transcript_mismatch"
    task = Path(policy["task"])
    if hashlib.sha256(task.read_bytes()).hexdigest() != policy["task_sha256"]:
        return "task_changed"
    name, data = event.get("tool_name"), event.get("tool_input", {})
    if not isinstance(data, dict):
        return "invalid_input"
    read_ok, ack, skill_ok, receipt = _journal_state(policy)
    if name == "Read":
        path = Path(data.get("file_path", "")).resolve()
        files = {Path(x) for x in policy["read_files"]}
        roots = [Path(x) for x in policy["read_roots"]]
        if path not in files and not any(path.is_relative_to(x) for x in roots):
            return "read_outside_scope"
        if path == task.resolve():
            return None
    if not read_ok or not ack:
        return "ack_required_after_task_read"
    if not _release_valid(policy, receipt):
        return "work_release_required"
    if "dispatch" in policy:
        claim = _dispatch_identity(policy, **policy["dispatch"])
        if not all(_dispatch_matches(policy, phase, claim) for phase in ("receipt", "start")):
            return "work_dispatch_required"
    if name == "Read":
        return None
    if name == "Skill":
        if data.get("skill") not in policy["skills"] or data.get("args") != policy["skill_args"]:
            return "skill_outside_scope"
        return None
    if not skill_ok:
        return "native_skill_required"
    if name == "Bash":
        if data.get("command") not in policy["commands"]:
            return "command_outside_scope"
        if data.get("run_in_background") or data.get("dangerouslyDisableSandbox"):
            return "command_mode_outside_scope"
        if set(data) - {"command", "description", "timeout", "run_in_background"}:
            return "command_options_outside_scope"
        timeout = data.get("timeout", 120000)
        if not isinstance(timeout, (int, float)) or not 0 < timeout <= 120000:
            return "command_timeout_outside_scope"
        return None
    if name in ("Write", "Edit"):
        path = Path(data.get("file_path", "")).resolve()
        if path not in {Path(x) for x in policy["write_files"]}:
            return "write_outside_scope"
        return None
    return "tool_outside_scope"


def audit(policy, event, reason):
    # Do not retain source, command text or other potentially sensitive input.
    record = {"time": time.time(), "session_id": policy["session_id"],
              "tool_use_id": event.get("tool_use_id"), "tool": event.get("tool_name"),
              "decision": "deny" if reason else "defer", "reason": reason,
              "input_sha256": hashlib.sha256(json.dumps(event.get("tool_input"), sort_keys=True).encode()).hexdigest()}
    with Path(policy["audit_log"]).open("a", encoding="utf-8") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        stream.write(json.dumps(record) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("policy")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--claim", choices=("receipt", "start"))
    action.add_argument("--release", action="store_true", help="seal the completed receipt turn once")
    parser.add_argument("--task-id")
    parser.add_argument("--recipient")
    args = parser.parse_args()
    if args.release:
        if args.task_id or args.recipient:
            parser.error("--release takes only the pinned policy")
        try:
            receipt = release_work(json.loads(Path(args.policy).read_text()))
        except FileExistsError:
            parser.exit(2, "Release already sealed. Keep the existing receipt.\n")
        except (AttributeError, KeyError, OSError, TypeError, ValueError):
            parser.exit(2, "Cannot seal the release. Check the completed acknowledgment and pinned evidence.\n")
        print(json.dumps(receipt))
        return
    if args.claim:
        if not args.task_id or not args.recipient:
            parser.error("--claim needs --task-id and --recipient")
        try:
            policy = json.loads(Path(args.policy).read_text())
            result = claim_dispatch(policy, args.task_id, args.recipient, args.claim)
        except FileExistsError:
            parser.exit(2, "Send already reserved. Reconcile the existing session.\n")
        except (AttributeError, KeyError, OSError, TypeError, ValueError):
            parser.exit(2, "Cannot reserve the send. Check the pinned handoff evidence.\n")
        print(json.dumps(result))
        return
    try:
        policy = json.loads(Path(args.policy).read_text())
        event = json.load(sys.stdin)
        reason = decision(policy, event)
        audit(policy, event, reason)
    except Exception:
        reason = "audit_unavailable"
    if reason:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
              "permissionDecision": "deny", "permissionDecisionReason": "Helm: " + reason}}))
    # No allow verdict: ordinary permissions and other denials remain in force.


if __name__ == "__main__":
    main()
