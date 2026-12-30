#!/usr/bin/env python3
"""Summarize recorded native review evidence without performing access checks.

This diagnostic cannot authenticate provider receipts or authorize a request.
"""
import sys

if __name__ == "__main__" and not sys.flags.isolated:
    raise SystemExit("Run the native review diagnostic with python3 -I -B.")

import argparse
import json
from pathlib import Path


def status(observation, key, choices):
    value = observation.get(key)
    return value if isinstance(value, str) and value in choices else "unknown"


def summarize(observation):
    if not isinstance(observation, dict):
        raise ValueError("observation must be an object")
    route = observation.get("route")
    receipt = observation.get("capability_receipt")
    evidence = (
        isinstance(route, str) and bool(route.strip())
        and isinstance(receipt, dict) and receipt.get("route") == route
        and receipt.get("contract_verified") is True
        and isinstance(receipt.get("reference"), str)
        and bool(receipt["reference"].strip())
    )
    request = status(observation, "request_decision", ("denied", "accepted"))
    return {
        "route": route if isinstance(route, str) else None,
        "included_usage": status(observation, "included_usage", ("available", "exhausted")),
        "credit_continuation": status(observation, "credit_continuation", ("off", "on")),
        "client_authentication": status(observation, "client_authentication", ("confirmed", "denied")),
        "model_selection": status(observation, "model_selection", ("supported", "unsupported")),
        "effort_selection": status(observation, "effort_selection", ("supported", "unsupported")),
        "separate_application_access": status(observation, "separate_application_access", ("denied", "confirmed")),
        "request_decision": request,
        "request_hold": {"denied": "preserve_denial", "accepted": "preserve_existing_holds",
                         "unknown": "preserve_existing_holds_and_pause"}[request],
        "route_capability_evidence": "matching_reference_reported" if evidence else "unknown",
        "missing_evidence": None if evidence else "documented provider capability receipt for the exact native route",
        "authority": "diagnostic_only",
    }


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate observation key")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError("invalid JSON constant")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observation", type=Path)
    args = parser.parse_args()
    try:
        with args.observation.open("rb") as handle:
            raw = handle.read(65537)
        if len(raw) > 65536:
            raise ValueError("observation too large")
        result = summarize(json.loads(raw, object_pairs_hook=unique_object, parse_constant=reject_constant))
    except (OSError, ValueError, RecursionError):
        print(json.dumps({"authority": "diagnostic_only", "error": "invalid observation",
                          "request_hold": "preserve_existing_holds_and_pause"}))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
