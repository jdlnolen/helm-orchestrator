# Check offline host helpers before work

Apply this contract when a host selects tests or validates retained model output. A helper failure is a host failure. It grants no new provider call, test cycle, deadline or project authority. Keep held work stopped.

## Resume exact test coverage

Prefer a structured result written by the test runner from `TestCase.id()` and `addSuccess`. For a retained verbose unittest log, pin the runner, source, command and complete original output. Parse full IDs, never display names or a count. Treat skips, expected failures, subtests and incomplete records separately. They are not successful full test IDs. Do not infer success from an exit code, a summary or a truncated tail.

This recipe handles the standard verbose record with no test descriptions, including warning lines between its header and final status. Its input is trusted runner output, not arbitrary test-controlled text. Use structured results when output can imitate runner records. Unsupported formats require review; do not adapt the pattern silently. `historical_ids` is the exact discovery inventory for the original source.

```python
import math
import re

def passed_ids(log, historical_ids):
    header = re.compile(r"^(\S+) \(([^()\r\n]+)\) \.\.\.(.*)$")
    terminal = re.compile(r"^(ok|FAIL|ERROR|skipped .+|expected failure|unexpected success)$")
    passed, seen, pending = set(), set(), None
    for line in log.splitlines():
        match = header.fullmatch(line)
        status = None
        if match:
            name, identity, suffix = match.groups()
            if pending is not None or identity not in historical_ids or identity in seen:
                raise ValueError("unknown, repeated or incomplete test record")
            if name != identity.rsplit(".", 1)[-1]:
                raise ValueError("test name does not match its full ID")
            seen.add(identity)
            pending = identity
            status = suffix.strip() if terminal.fullmatch(suffix.strip()) else None
        elif pending is not None and terminal.fullmatch(line.strip()):
            status = line.strip()
        if status is not None:
            if not terminal.fullmatch(status):
                raise ValueError("unsupported test status")
            if status == "ok":
                passed.add(pending)
            pending = None
    # A trailing interrupted record has no successful result.
    return passed

def work_seconds(now, deadline, cleanup_reserve):
    if not all(math.isfinite(x) for x in (now, deadline, cleanup_reserve)) or cleanup_reserve < 0:
        raise ValueError("invalid clock or cleanup reserve")
    remaining = deadline - cleanup_reserve - now
    if remaining <= 0:
        raise TimeoutError("work cutoff reached; preserve cleanup reserve")
    return remaining
```

Before selecting tests, discover the complete current ID set on the frozen source. Record the old and current inventories and source hashes. Map renamed IDs explicitly and one to one. Reject unknown old IDs, missing targets, collisions and unexplained deleted IDs. A rename is not proof that a changed test passed. Force all IDs in each changed test module into the selected set. A changed production module also requires its relevant tests or the full suite; a name prefix alone does not prove impact coverage.

Translate the old successful IDs through the reviewed map. Let `reused` be the translated IDs excluding every forced rerun. Let `selected` be every current ID outside `reused`. Before execution, prove that both sets contain only current IDs, are disjoint, and their union equals the complete discovery set. Every forced rerun must be selected. Retain exact lists, not just counts. Reject discovery errors and an unexplained empty inventory.

Test the actual parser and selection helper offline before the continuation. Include direct success, multiline warnings, failure, skip, interrupted output, unknown IDs, renames, collisions and a changed module that previously passed. Check the actual retained log when authorized; invented fixtures alone do not establish historical coverage.

Use one monotonic clock and the original absolute deadline. Check `work_seconds` before startup, after waits and before each next test or batch. Bound the process and waits by the remaining work interval. Never clamp an expired interval to a positive timeout, round it up, reset the clock or consume the cleanup reserve. At the cutoff, stop only owned processes and verify cleanup within its reserve. If cleanup exceeds it, record the overrun and stop. No finite timeout proves that an unbounded callback or child will stop; verify the host watchdog and exact-process cleanup.

Report a partial run as partial. Reconcile actual successful IDs with the selected set after execution. Missing, failed and interrupted tests remain uncovered. A resume does not convert multiple changed source snapshots into one passing full suite.

## Check the output validator before dispatch

Follow [qualification preflight](qualification-preflight.md#exercise-the-host-checker-offline). Keep the framed request, decoder contract, role criteria and retained response bound to the same planned call. Offline replay makes no native request and does not repair an answer.
