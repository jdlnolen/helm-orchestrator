"""Unit tests for the bounded worker startup driver.

A simulated host supplies captures and records inputs. No test starts a
process, reads a terminal, calls a model or uses a network.
"""

import math
import sys
import unittest
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "scripts"))

import worker_startup as ws  # noqa: E402

START = 100.0
DIGEST_A = "sha256:" + "a" * 64
DIGEST_B = "sha256:" + "b" * 64


def make_config(**overrides):
    values = dict(
        session_id="session-alpha",
        workspace="/work/alpha",
        prompt_pointer="Read /work/alpha/TASK.md and follow it.",
        prompt_digest=DIGEST_A,
        expected_model="model-one",
        expected_effort="high",
        prompt_deadline=START + 60,
        worker_deadline=START + 600,
        batch_deadline=START + 900,
        max_observations=40,
        max_inputs=6,
        poll_interval=1.0,
        scroll_input="PageDown",
        close_usage_input="Escape",
    )
    values.update(overrides)
    return ws.Config(**values)


class FakeClock:
    def __init__(self, start=START):
        self.now = start
        self.sleeps = []

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


class FakeHost:
    """A simulated client session. It changes screens only when it gets input."""

    def __init__(self, config, clock, *, start="idle", trust=True, allowance=True,
                 credits_off=True, pages=2, loading=1, model=None, effort=None,
                 receipt="match", receipt_delay=1, session=None, workspace=None,
                 fail_on=None, repeat_ids=False, capture_lag=0.0, hooks=None):
        self.config = config
        self.clock = clock
        self.state = start
        self.page = 0
        self.trust = trust
        self.allowance = allowance
        self.credits = credits_off
        self.pages = pages
        self.loading_left = loading
        self.model = config.expected_model if model is None else model
        self.effort = config.expected_effort if effort is None else effort
        self.receipt = receipt
        self.receipt_wait = receipt_delay
        self.session = config.session_id if session is None else session
        self.workspace = config.workspace if workspace is None else workspace
        self.fail_on = fail_on
        self.repeat_ids = repeat_ids
        self.capture_lag = capture_lag
        self.hooks = hooks or {}
        self.captures = 0
        self.sent = []
        self.prompted = False

    def capture(self):
        self.captures += 1
        hook = self.hooks.get(self.captures)
        if hook:
            hook(self)
        if self.state == "usage_loading":
            if self.loading_left == 0:
                self.state, self.page = "usage", 1
            else:
                self.loading_left -= 1
        shown = self.state
        if self.state == "prompted":
            if self.receipt_wait == 0:
                self.state = shown = "receipt"
            else:
                self.receipt_wait -= 1
                shown = "ready"
        fields = {}
        if shown in ("idle", "ready"):
            fields["trust_verified"] = self.trust
        if shown == "usage":
            fields["usage_verified"] = self.allowance
            fields["credits_off"] = self.credits if self.page >= self.pages else None
        if shown == "ready":
            fields.update(usage_verified=self.allowance, credits_off=self.credits,
                          observed_model=self.model, observed_effort=self.effort)
        if shown == "receipt":
            fields["receipt_digest"] = {"match": self.config.prompt_digest,
                                        "wrong": DIGEST_B, "none": None}[self.receipt]
        token = f"{shown}|{self.page}|{sorted(fields.items(), key=lambda kv: kv[0])}"
        capture_id = "cap-1" if self.repeat_ids else f"cap-{self.captures}"
        return ws.Observation(capture_id=capture_id, session_id=self.session,
                              workspace=self.workspace, state=shown, state_token=token,
                              captured_at=self.clock() - self.capture_lag, **fields)

    def send(self, action):
        self.sent.append((action.purpose, action.payload))
        if self.fail_on == action.purpose:
            raise OSError("simulated send failure")
        if action.purpose == "usage":
            self.state = "usage_loading"
        elif action.purpose == "scroll":
            self.page = min(self.page + 1, self.pages)
        elif action.purpose == "close_usage":
            self.state = "ready"
        elif action.purpose == "prompt":
            self.state = "prompted"


def drive(config=None, *, prompt_attempted=False, clock=None, **host_options):
    config = config or make_config()
    clock = clock or FakeClock()
    host = FakeHost(config, clock, **host_options)
    result = ws.run(host, config, clock, clock.sleep, prompt_attempted=prompt_attempted)
    return result, host, clock


def obs(config, capture_id, now, **fields):
    values = dict(capture_id=capture_id, session_id=config.session_id,
                  workspace=config.workspace, state="idle", state_token="idle-token",
                  captured_at=now, trust_verified=True)
    values.update(fields)
    return ws.Observation(**values)


class SuccessTests(unittest.TestCase):
    def test_full_startup_reaches_verified_receipt(self):
        config = make_config()
        result, host, _ = drive(config, pages=2, loading=2)
        self.assertEqual((result.phase, result.reason), ("complete", "receipt_verified"))
        self.assertEqual(host.sent, [("usage", "/usage"), ("scroll", "PageDown"),
                                     ("close_usage", "Escape"),
                                     ("prompt", config.prompt_pointer)])
        self.assertEqual(result.input_count, 4)
        self.assertEqual(result.observation_count, host.captures)
        self.assertTrue(result.prompt_attempted)
        self.assertTrue(result.receipt_verified)
        self.assertTrue(result.usage_closed)
        self.assertEqual((result.trust_verified, result.usage_verified, result.credits_off),
                         (True, True, True))
        self.assertEqual((result.observed_model, result.observed_effort), ("model-one", "high"))
        self.assertEqual(result.prompt_digest, config.prompt_digest)
        for name in ("usage_requested_at", "usage_verified_at", "prompt_attempted_at",
                     "receipt_verified_at"):
            self.assertIsNotNone(getattr(result, name), name)

    def test_two_project_configurations_use_their_own_controls(self):
        alpha = make_config()
        beta = make_config(session_id="session-beta", workspace="/srv/beta",
                           prompt_pointer="Open /srv/beta/brief.md now.",
                           prompt_digest=DIGEST_B, expected_model="model-two",
                           expected_effort="medium", usage_input="/status usage",
                           scroll_input="j", close_usage_input="q")
        result_a, host_a, _ = drive(alpha, pages=1, loading=0)
        result_b, host_b, _ = drive(beta, pages=3, loading=1)
        self.assertEqual(result_a.phase, "complete")
        self.assertEqual(result_b.phase, "complete")
        self.assertEqual(host_a.sent, [("usage", "/usage"), ("close_usage", "Escape"),
                                       ("prompt", alpha.prompt_pointer)])
        self.assertEqual(host_b.sent, [("usage", "/status usage"), ("scroll", "j"),
                                       ("scroll", "j"), ("close_usage", "q"),
                                       ("prompt", beta.prompt_pointer)])

    def test_result_contains_no_ui_payload(self):
        result, host, _ = drive()
        self.assertEqual(result.phase, "complete")
        text = repr(result)
        self.assertNotIn("|", text)  # state tokens from the simulated host contain "|"
        self.assertNotIn("PageDown", text)


class GateTests(unittest.TestCase):
    def assert_blocked_without_input(self, reason, **host_options):
        result, host, _ = drive(**host_options)
        self.assertEqual((result.phase, result.reason), ("blocked", reason))
        self.assertEqual(host.sent, [])
        self.assertEqual(result.input_count, 0)
        return result

    def test_unknown_needs_user_and_stopped_screens_block(self):
        self.assert_blocked_without_input("unknown_screen", start="unknown")
        self.assert_blocked_without_input("needs_user", start="needs_user")
        self.assert_blocked_without_input("worker_stopped", start="stopped")

    def test_missing_trust_blocks(self):
        self.assert_blocked_without_input("trust_unverified", trust=None)
        self.assert_blocked_without_input("trust_unverified", trust=False)

    def test_wrong_session_or_workspace_blocks(self):
        self.assert_blocked_without_input("session_mismatch", session="session-other")
        self.assert_blocked_without_input("workspace_mismatch", workspace="/work/other")

    def test_ready_without_driver_usage_check_blocks(self):
        self.assert_blocked_without_input("usage_not_verified", start="ready")

    def test_usage_view_without_request_blocks(self):
        self.assert_blocked_without_input("usage_not_requested", start="usage_loading")

    def test_credits_enabled_blocks_before_prompt(self):
        result, host, _ = drive(credits_off=False)
        self.assertEqual((result.phase, result.reason), ("blocked", "credits_enabled"))
        self.assertNotIn("prompt", [purpose for purpose, _ in host.sent])
        self.assertIs(result.credits_off, False)

    def test_unknown_credits_blocks_after_last_page(self):
        result, host, _ = drive(credits_off=None, pages=2)
        self.assertEqual((result.phase, result.reason), ("blocked", "usage_incomplete"))
        self.assertEqual(host.sent, [("usage", "/usage"), ("scroll", "PageDown"),
                                     ("scroll", "PageDown")])

    def test_unknown_credits_without_scroll_control_blocks(self):
        config = make_config(scroll_input=None)
        result, host, _ = drive(config, pages=2)
        self.assertEqual((result.phase, result.reason), ("blocked", "usage_incomplete"))
        self.assertEqual(host.sent, [("usage", "/usage")])

    def test_missing_allowance_blocks(self):
        result, host, _ = drive(allowance=False)
        self.assertEqual((result.phase, result.reason), ("blocked", "allowance_unavailable"))
        self.assertEqual(host.sent, [("usage", "/usage")])

    def test_ready_prompt_rechecks_current_gates(self):
        # Capture eight is the first ready prompt after the usage view closes.
        cases = (("credits", None, "credits_unverified"), ("credits", False, "credits_enabled"),
                 ("allowance", None, "allowance_unverified"), ("trust", None, "trust_unverified"))
        for field, value, reason in cases:
            with self.subTest(field=field, value=value):
                result, host, _ = drive(loading=1, pages=2,
                                        hooks={8: lambda h, f=field, v=value: setattr(h, f, v)})
                self.assertEqual((result.phase, result.reason), ("blocked", reason))
                self.assertNotIn("prompt", [purpose for purpose, _ in host.sent])

    def test_model_or_effort_mismatch_blocks_prompt(self):
        for model, effort, reason in (("model-other", None, "model_mismatch"),
                                      (None, "low", "effort_mismatch")):
            with self.subTest(reason=reason):
                result, host, _ = drive(model=model, effort=effort)
                self.assertEqual((result.phase, result.reason), ("blocked", reason))
                self.assertFalse(result.prompt_attempted)
                self.assertNotIn("prompt", [purpose for purpose, _ in host.sent])
                self.assertEqual(result.observed_model, model or "model-one")


class BindingTests(unittest.TestCase):
    def test_changed_state_before_input_stops_without_sending(self):
        def interrupt(host):
            host.state = "needs_user"
        result, host, _ = drive(hooks={2: interrupt})
        self.assertEqual((result.phase, result.reason), ("blocked", "state_changed_before_input"))
        self.assertEqual(host.sent, [])
        self.assertEqual(result.input_count, 0)

    def test_changed_gate_token_before_prompt_stops_without_sending(self):
        config = make_config()

        def drop_trust(host):
            host.trust = None
        # Captures: idle, idle(confirm), loading, usage p1, confirm, usage p2, confirm,
        # ready, confirm. The ninth capture confirms the prompt input.
        result, host, _ = drive(config, loading=1, pages=2, hooks={9: drop_trust})
        self.assertEqual((result.phase, result.reason), ("blocked", "state_changed_before_input"))
        self.assertNotIn("prompt", [purpose for purpose, _ in host.sent])
        self.assertFalse(result.prompt_attempted)

    def test_repeated_capture_id_cannot_authorize_input(self):
        result, host, _ = drive(repeat_ids=True)
        self.assertEqual((result.phase, result.reason), ("blocked", "stale_capture"))
        self.assertEqual(host.sent, [])

    def test_old_capture_never_authorizes_input(self):
        config = make_config(max_observations=5)
        result, host, _ = drive(config, capture_lag=config.max_capture_age + 1)
        self.assertEqual((result.phase, result.reason), ("blocked", "observation_cap"))
        self.assertEqual(host.sent, [])
        self.assertEqual(host.captures, 5)

    def test_step_treats_repeated_capture_as_observation_only(self):
        config = make_config()
        driver = ws.Driver(config)
        first = driver.step(obs(config, "c1", START), START)
        self.assertEqual((first.kind, first.purpose), ("input", "usage"))
        again = driver.step(obs(config, "c1", START), START + 0.5)
        self.assertEqual((again.kind, again.reason), ("observe", "stale_capture"))

    def test_confirm_rejects_unplanned_action(self):
        config = make_config()
        driver = ws.Driver(config)
        driver.step(obs(config, "c1", START), START)
        forged = ws.Action(kind="input", reason="forged", purpose="prompt",
                           payload=config.prompt_pointer)
        verdict = driver.confirm(forged, obs(config, "c2", START), START)
        self.assertEqual((verdict.kind, verdict.reason), ("stop", "unplanned_input"))

    def test_planned_action_alone_does_not_count_as_input(self):
        config = make_config()
        driver = ws.Driver(config)
        action = driver.step(obs(config, "c1", START), START)
        driver.confirm(action, obs(config, "c2", START), START)
        self.assertEqual(driver.result().input_count, 0)
        self.assertFalse(driver.result().usage_requested_at)
        driver.record_input(action, delivered=True)
        self.assertEqual(driver.result().input_count, 1)

    def test_clock_regression_and_non_finite_clock_block(self):
        config = make_config()
        driver = ws.Driver(config)
        driver.step(obs(config, "c1", START + 5), START + 5)
        verdict = driver.step(obs(config, "c2", START + 4), START + 4)
        self.assertEqual((verdict.phase, verdict.reason), ("blocked", "clock_regressed"))

        clock = FakeClock()
        clock.now = math.nan
        result, host, _ = drive(clock=clock)
        self.assertEqual((result.phase, result.reason), ("blocked", "invalid_clock"))
        self.assertEqual(host.captures, 0)


class LimitTests(unittest.TestCase):
    def test_earliest_deadline_stops_without_waiting_past_it(self):
        for name in ws.DEADLINES:
            with self.subTest(deadline=name):
                deadlines = {"prompt_deadline": START + 60, "worker_deadline": START + 600,
                             "batch_deadline": START + 900}
                deadlines[name] = START + 3.5
                config = make_config(**deadlines)
                result, host, clock = drive(config, loading=1000)
                self.assertEqual((result.phase, result.reason), ("expired", f"{name}_passed"))
                self.assertEqual(clock.now, START + 3.5)
                self.assertEqual(host.sent, [("usage", "/usage")])

    def test_observation_cap_is_exact(self):
        config = make_config(max_observations=4)
        result, host, _ = drive(config, loading=1000)
        self.assertEqual((result.phase, result.reason), ("blocked", "observation_cap"))
        self.assertEqual(host.captures, 4)
        self.assertEqual(result.observation_count, 4)

    def test_input_cap_is_exact(self):
        config = make_config(max_inputs=2)
        result, host, _ = drive(config, pages=2)
        self.assertEqual((result.phase, result.reason), ("blocked", "input_cap"))
        self.assertEqual(len(host.sent), 2)
        self.assertEqual(result.input_count, 2)


class ReceiptTests(unittest.TestCase):
    def prompts(self, host):
        return [payload for purpose, payload in host.sent if purpose == "prompt"]

    def test_receipt_without_digest_stays_pending(self):
        config = make_config(max_observations=20)
        result, host, _ = drive(config, receipt="none")
        self.assertEqual((result.phase, result.reason), ("pending", "observation_cap"))
        self.assertEqual(len(self.prompts(host)), 1)
        self.assertFalse(result.receipt_verified)

    def test_receipt_with_wrong_digest_blocks(self):
        result, host, _ = drive(receipt="wrong")
        self.assertEqual((result.phase, result.reason), ("blocked", "receipt_mismatch"))
        self.assertEqual(len(self.prompts(host)), 1)
        self.assertFalse(result.receipt_verified)

    def test_prompt_is_never_resent_while_receipt_is_missing(self):
        config = make_config(max_observations=25)
        result, host, _ = drive(config, receipt_delay=1000)
        self.assertEqual((result.phase, result.reason), ("pending", "observation_cap"))
        self.assertEqual(len(self.prompts(host)), 1)
        self.assertEqual(result.input_count, 4)

    def test_prompt_send_failure_is_uncertain_and_not_replayed(self):
        result, host, _ = drive(fail_on="prompt")
        self.assertEqual((result.phase, result.reason), ("pending", "prompt_delivery_uncertain"))
        self.assertEqual(len(self.prompts(host)), 1)
        self.assertTrue(result.prompt_attempted)
        self.assertEqual(result.input_count, 4)

    def test_other_send_failure_blocks(self):
        result, host, _ = drive(fail_on="usage")
        self.assertEqual((result.phase, result.reason), ("blocked", "input_delivery_uncertain"))
        self.assertEqual(result.input_count, 1)

    def test_prior_prompt_attempt_refuses_all_input(self):
        config = make_config(max_observations=6)
        result, host, _ = drive(config, prompt_attempted=True)
        self.assertEqual(host.sent, [])
        self.assertEqual((result.phase, result.reason), ("pending", "observation_cap"))
        self.assertTrue(result.prompt_attempted)

    def test_prior_prompt_attempt_accepts_bound_receipt(self):
        result, host, _ = drive(prompt_attempted=True, start="prompted", receipt_delay=0)
        self.assertEqual((result.phase, result.reason), ("complete", "receipt_verified"))
        self.assertEqual(host.sent, [])

    def test_receipt_before_prompt_blocks(self):
        result, host, _ = drive(start="prompted", receipt_delay=0)
        self.assertEqual((result.phase, result.reason), ("blocked", "unexpected_receipt"))
        self.assertEqual(host.sent, [])


class ConfigTests(unittest.TestCase):
    def test_invalid_config_is_rejected(self):
        bad = [
            {"session_id": ""},
            {"prompt_pointer": "line one\nline two"},
            {"prompt_pointer": "x" * (ws.MAX_POINTER_LENGTH + 1)},
            {"batch_deadline": math.inf},
            {"worker_deadline": math.nan},
            {"max_observations": 0},
            {"max_inputs": True},
            {"poll_interval": 0},
            {"scroll_input": ""},
        ]
        for override in bad:
            with self.subTest(override=override):
                with self.assertRaises(ValueError):
                    make_config(**override)

    def test_config_and_records_are_frozen(self):
        config = make_config()
        with self.assertRaises(Exception):
            config.max_inputs = 99  # type: ignore[misc]
        observation = obs(config, "c1", START)
        self.assertEqual(replace(observation, capture_id="c2").capture_id, "c2")
        with self.assertRaises(Exception):
            observation.state = "ready"  # type: ignore[misc]




class SubscriptionOnlyTests(unittest.TestCase):
    def observation(self, **kw):
        values=dict(capture_id='sub-1',session_id='session-alpha',workspace='/work/alpha',state='idle',state_token='idle-safe',captured_at=START,trust_verified=True,credits_off=None,subscription_verified=True,observed_model='model-one',observed_effort='high')
        values.update(kw)
        return ws.Observation(**values)

    def test_subscription_attempt_needs_no_remaining_usage_or_cost_status(self):
        driver=ws.Driver(make_config(usage_policy='subscription_only'))
        action=driver.step(self.observation(),START)
        self.assertEqual((action.kind,action.purpose),('input','prompt'))
        self.assertIsNone(driver.result().usage_verified)
        self.assertIsNone(driver.result().credits_off)

    def test_subscription_attempt_rejects_known_paid_route_and_uncleared_identity(self):
        for field,value in [('credits_off',False),('subscription_verified',None),('subscription_verified',False),('trust_verified',None),('observed_model','wrong'),('observed_effort','wrong')]:
            with self.subTest(field=field,value=value):
                action=ws.Driver(make_config(usage_policy='subscription_only')).step(self.observation(**{field:value}),START)
                self.assertEqual(action.kind,'stop')

    def test_usage_policy_is_explicit_and_validated(self):
        with self.assertRaises(ValueError):
            make_config(usage_policy='skip_everything')

    def test_subscription_prompt_receipt_and_no_replay(self):
        d=ws.Driver(make_config(usage_policy='subscription_only'))
        first=self.observation()
        action=d.step(first,START)
        fresh=replace(first,capture_id='sub-2',captured_at=START+0.1)
        self.assertEqual(d.confirm(action,fresh,START+0.1),action)
        d.record_input(action,delivered=True)
        waiting=d.step(replace(first,capture_id='sub-3',captured_at=START+0.2),START+0.2)
        self.assertEqual(waiting.kind,'observe')
        receipt=d.step(replace(first,capture_id='sub-4',captured_at=START+0.3,state='receipt',receipt_digest=DIGEST_A),START+0.3)
        self.assertEqual(receipt.phase,'complete')
        self.assertEqual(d.result().input_count,1)

    def test_changed_subscription_evidence_blocks_input(self):
        d=ws.Driver(make_config(usage_policy='subscription_only'))
        first=self.observation()
        action=d.step(first,START)
        result=d.confirm(action,replace(first,capture_id='sub-2',captured_at=START+0.1,subscription_verified=False),START+0.1)
        self.assertEqual(result.kind,'stop')
        self.assertFalse(d.result().prompt_attempted)

    def test_subscription_policy_does_not_extend_deadline(self):
        d=ws.Driver(make_config(usage_policy='subscription_only'))
        action=d.step(self.observation(captured_at=START+60),START+60)
        self.assertEqual(action.phase,'expired')

    def test_resume_does_not_repeat_subscription_prompt(self):
        d=ws.Driver(make_config(usage_policy='subscription_only'),prompt_attempted=True)
        self.assertEqual(d.step(self.observation(),START).kind,'observe')


class BusyReceiptTests(unittest.TestCase):
    def observation(self, **kw):
        return SubscriptionOnlyTests().observation(**kw)

    def sent(self, **limits):
        d=ws.Driver(make_config(usage_policy='subscription_only',**limits))
        o=self.observation()
        action=d.step(o,START)
        d.confirm(action,replace(o,capture_id='sent-2',captured_at=START+.1),START+.1)
        d.record_input(action,delivered=True)
        return d,o

    def test_busy_worker_is_observed_until_receipt_without_replay(self):
        d,o=self.sent()
        busy=replace(o,capture_id='busy-3',captured_at=START+.2,state='busy',state_token='working',trust_verified=None,subscription_verified=None,credits_off=None)
        action=d.step(busy,START+.2)
        self.assertEqual(action.kind,'observe')
        self.assertFalse(d.result().receipt_verified)
        receipt=replace(busy,capture_id='receipt-4',captured_at=START+.3,state='receipt',receipt_digest=DIGEST_A)
        self.assertEqual(d.step(receipt,START+.3).phase,'complete')
        self.assertEqual(d.result().input_count,1)

    def test_busy_before_task_does_not_send_prompt(self):
        d=ws.Driver(make_config(usage_policy='subscription_only'))
        action=d.step(self.observation(state='busy'),START)
        self.assertEqual((action.kind,action.reason),('stop','unexpected_busy'))
        self.assertFalse(d.result().prompt_attempted)

    def test_busy_keeps_original_deadline_and_observation_cap(self):
        d,o=self.sent()
        self.assertEqual(d.step(replace(o,capture_id='expiry',state='busy',captured_at=START+60),START+60).phase,'expired')
        d,o=self.sent(max_observations=3)
        self.assertEqual(d.step(replace(o,capture_id='busy-3',state='busy',captured_at=START+.2),START+.2).kind,'observe')
        self.assertEqual(d.step(replace(o,capture_id='busy-4',state='busy',captured_at=START+.3),START+.3).reason,'observation_cap')

    def test_unknown_and_permission_after_prompt_still_stop_input(self):
        for state in ['unknown','needs_user','stopped']:
            d,o=self.sent()
            self.assertEqual(d.step(replace(o,capture_id='blocked-3',state=state,captured_at=START+.2),START+.2).kind,'stop')
            self.assertEqual(d.result().input_count,1)


if __name__ == "__main__":
    unittest.main()
