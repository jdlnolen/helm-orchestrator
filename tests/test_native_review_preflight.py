import json
import subprocess
import tempfile
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from native_review_preflight import summarize


class NativeReviewPreflightTest(unittest.TestCase):
    def test_request_denial_remains_binding_despite_available_usage(self):
        result = summarize({"route": "native-codex", "included_usage": "available",
                            "credit_continuation": "off", "request_decision": "denied",
                            "model_selection": "supported"})
        self.assertEqual(result["request_hold"], "preserve_denial")
        self.assertEqual(result["included_usage"], "available")
        self.assertEqual(result["route_capability_evidence"], "unknown")
        self.assertEqual(result["authority"], "diagnostic_only")

    def test_separate_portal_denial_does_not_change_client_status(self):
        result = summarize({"route": "native-codex", "client_authentication": "confirmed",
                            "separate_application_access": "denied"})
        self.assertEqual(result["client_authentication"], "confirmed")
        self.assertEqual(result["separate_application_access"], "denied")
        self.assertEqual(result["route_capability_evidence"], "unknown")

    def test_failed_or_missing_usage_is_unknown(self):
        for value in ("query_failed", None):
            self.assertEqual(summarize({"included_usage": value})["included_usage"], "unknown")

    def test_capability_reference_is_route_bound_and_never_clears_denial(self):
        observation = {"route": "native-codex", "request_decision": "denied",
                       "capability_receipt": {"route": "other-client", "contract_verified": True,
                                              "reference": "synthetic-receipt"}}
        self.assertEqual(summarize(observation)["route_capability_evidence"], "unknown")
        observation["capability_receipt"]["route"] = "native-codex"
        result = summarize(observation)
        self.assertEqual(result["route_capability_evidence"], "matching_reference_reported")
        self.assertEqual(result["request_hold"], "preserve_denial")
        self.assertEqual(result["authority"], "diagnostic_only")

    def test_missing_contract_cannot_be_attestation(self):
        result = summarize({"route": "native-codex",
                            "capability_receipt": {"route": "native-codex", "reference": "synthetic"}})
        self.assertEqual(result["route_capability_evidence"], "unknown")

    def test_accepted_request_does_not_clear_existing_holds(self):
        result = summarize({"route": "native-codex", "request_decision": "accepted",
                            "model_selection": "supported", "effort_selection": "unsupported",
                            "capability_receipt": {"route": "native-codex", "contract_verified": True,
                                                   "reference": "synthetic"}})
        self.assertEqual(result["request_hold"], "preserve_existing_holds")
        self.assertEqual(result["model_selection"], "supported")
        self.assertEqual(result["effort_selection"], "unsupported")
        self.assertEqual(result["authority"], "diagnostic_only")

    def test_isolated_cli_diagnostic_only(self):
        script = Path(__file__).resolve().parents[1] / "scripts/native_review_preflight.py"
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory) / "observation.json"
            fixture.write_text('{"route":"synthetic","request_decision":"denied"}')
            result = subprocess.run([sys.executable, "-I", "-B", str(script), str(fixture)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout)["request_hold"], "preserve_denial")
            for invalid in (
                '{"request_decision":"denied","request_decision":"accepted"}',
                '{"capability_receipt":{"route":"a","route":"b"}}',
                '{"request_decision":NaN}',
                '{"request_decision":Infinity}',
                '{"request_decision":-Infinity}',
            ):
                fixture.write_text(invalid)
                result = subprocess.run([sys.executable, "-I", "-B", str(script), str(fixture)],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(json.loads(result.stdout)["authority"], "diagnostic_only")
                self.assertEqual(json.loads(result.stdout)["request_hold"], "preserve_existing_holds_and_pause")

    def test_unknown_request_state_preserves_existing_holds_and_pauses(self):
        for value in (None, "Denied", "rejected", True):
            result = summarize({"request_decision": value})
            self.assertEqual(result["request_decision"], "unknown")
            self.assertEqual(result["request_hold"], "preserve_existing_holds_and_pause")
