"""Bounded startup driver for one task-owned worker session.

Use this module to move one worker session from an idle prompt to a
verified task receipt. The module plans each action. A host adapter
makes the captures and sends the inputs.

Sequence for the legacy strict policy:

1. Idle prompt with verified trust: send the usage control one time.
2. Usage view loading: observe.
3. Usage view: scroll until the allowance and credit fields show, then
   close the view. Scroll one time for each different screen.
4. Ready prompt with all gates clear: send the task pointer one time.
5. Receipt with the expected prompt digest: stop with phase "complete".

The subscription_only policy sends no usage control. It requires current
subscription-route evidence on the ready capture. Unknown credit status and
remaining allowance do not block startup. A known paid route still stops. The host handles an actual provider limit.
Strict remains the API default for existing adapters and frozen protocols.

Limits:

- The module uses only the Python standard library. It does not start
  processes, read terminals, call models, use credentials or contain
  project paths. The host adapter does these things.
- The adapter classifies each capture and binds it to one owned
  session. This module cannot verify that work. Adapter correctness is
  an external gate, and tests of this module do not prove it.
- The module never accepts workspace trust or tool permission. An
  authorized host adapter must resolve those gates before startup.
- A model or effort header records the client selection only. It does
  not prove which model served a response.
- A successful send proves an input attempt only. Only a receipt bound
  to the expected prompt digest proves delivery.
- The module never sends the task pointer two times. After any prompt
  attempt it sends no input. A host that restarts after a prompt
  attempt must pass ``prompt_attempted=True``.
- The module never moves a deadline. All clock values must come from
  one monotonic clock.

Results contain phase, reason, counts, gate values, model labels, the
expected prompt digest and monotonic event times. They never contain
capture text, state tokens or input payloads.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Callable, Optional, Protocol

STATES = frozenset({"idle", "usage", "usage_loading", "ready", "receipt", "busy",
                    "unknown", "needs_user", "stopped"})
DEADLINES = ("prompt_deadline", "worker_deadline", "batch_deadline")
MAX_POINTER_LENGTH = 512

_BLOCKING_STATES = {"unknown": "unknown_screen", "needs_user": "needs_user",
                    "stopped": "worker_stopped"}


def _finite(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _line(value) -> bool:
    return isinstance(value, str) and value.strip() != "" and "\n" not in value and "\r" not in value


@dataclass(frozen=True)
class Config:
    """Fixed startup settings for one session. Deadlines are absolute monotonic times."""

    session_id: str
    workspace: str
    prompt_pointer: str
    prompt_digest: str
    expected_model: str
    expected_effort: str
    prompt_deadline: float
    worker_deadline: float
    batch_deadline: float
    max_observations: int
    max_inputs: int
    poll_interval: float
    usage_input: str = "/usage"
    scroll_input: Optional[str] = None
    close_usage_input: Optional[str] = None
    max_capture_age: float = 5.0
    usage_policy: str = "strict"

    def __post_init__(self):
        if self.usage_policy not in ("strict", "subscription_only"):
            raise ValueError("usage_policy must be strict or subscription_only")
        for name in ("session_id", "workspace", "prompt_digest", "expected_model",
                     "expected_effort", "usage_input"):
            if not _line(getattr(self, name)):
                raise ValueError(f"{name} must be a non-empty single line")
        if not _line(self.prompt_pointer) or len(self.prompt_pointer) > MAX_POINTER_LENGTH:
            raise ValueError(f"prompt_pointer must be one line of at most {MAX_POINTER_LENGTH} characters")
        for name in ("scroll_input", "close_usage_input"):
            value = getattr(self, name)
            if value is not None and not _line(value):
                raise ValueError(f"{name} must be None or a non-empty single line")
        for name in DEADLINES:
            if not _finite(getattr(self, name)):
                raise ValueError(f"{name} must be a finite number")
        for name in ("poll_interval", "max_capture_age"):
            value = getattr(self, name)
            if not _finite(value) or value <= 0:
                raise ValueError(f"{name} must be a finite positive number")
        for name in ("max_observations", "max_inputs"):
            value = getattr(self, name)
            if not isinstance(value, int) or isinstance(value, bool) or value < 1:
                raise ValueError(f"{name} must be a positive integer")


@dataclass(frozen=True)
class Observation:
    """One classified capture from the host adapter.

    ``capture_id`` is unique for each capture. ``state_token`` is a stable
    fingerprint of the screen state and its gate fields; it stays the same
    across captures of an unchanged screen. Gate fields use None for unknown.
    """

    capture_id: str
    session_id: str
    workspace: str
    state: str
    state_token: str
    captured_at: float
    observed_model: Optional[str] = None
    observed_effort: Optional[str] = None
    usage_verified: Optional[bool] = None
    credits_off: Optional[bool] = None
    trust_verified: Optional[bool] = None
    receipt_digest: Optional[str] = None
    subscription_verified: Optional[bool] = None


@dataclass(frozen=True)
class Action:
    """A planned action.

    ``kind`` is "observe" (wait ``wait`` seconds, send nothing), "input"
    (send ``payload`` for ``purpose``) or "stop" (end with ``phase``).
    Purposes are "usage", "scroll", "close_usage" and "prompt". Phases are
    "complete", "pending", "blocked" and "expired".
    """

    kind: str
    reason: str
    purpose: Optional[str] = None
    payload: Optional[str] = None
    wait: float = 0.0
    phase: Optional[str] = None


@dataclass(frozen=True)
class Result:
    """Safe startup metadata. Times are monotonic clock values."""

    phase: str
    reason: str
    observation_count: int
    input_count: int
    trust_verified: Optional[bool]
    usage_verified: Optional[bool]
    credits_off: Optional[bool]
    usage_closed: bool
    prompt_attempted: bool
    receipt_verified: bool
    prompt_digest: str
    expected_model: str
    expected_effort: str
    observed_model: Optional[str]
    observed_effort: Optional[str]
    last_state: Optional[str]
    last_capture_id: Optional[str]
    usage_requested_at: Optional[float]
    usage_verified_at: Optional[float]
    prompt_attempted_at: Optional[float]
    receipt_verified_at: Optional[float]


class Adapter(Protocol):
    def capture(self) -> Observation: ...

    def send(self, action: Action) -> None: ...


class Driver:
    """Startup state machine for one session.

    Call ``step`` for each new capture. For an "input" action, take a new
    capture, call ``confirm``, and send only the action it returns. Then
    call ``record_input`` for each send attempt, also when the send fails.
    """

    def __init__(self, config: Config, *, prompt_attempted: bool = False):
        if not isinstance(config, Config):
            raise TypeError("config must be a Config")
        self.config = config
        self._observations = 0
        self._inputs = 0
        self._seen_captures: set = set()
        self._scrolled_tokens: set = set()
        self._last_now: Optional[float] = None
        self._last_captured_at: Optional[float] = None
        self._last_observation: Optional[Observation] = None
        self._planned: Optional[tuple] = None
        self._confirmed: Optional[tuple] = None
        self._stop: Optional[Action] = None
        self._trust: Optional[bool] = None
        self._allowance: Optional[bool] = None
        self._credits_off: Optional[bool] = None
        self._observed_model: Optional[str] = None
        self._observed_effort: Optional[str] = None
        self._close_sent = False
        self._usage_closed = False
        self._prompt_attempted = bool(prompt_attempted)
        self._usage_requested_at: Optional[float] = None
        self._usage_verified_at: Optional[float] = None
        self._prompt_attempted_at: Optional[float] = None
        self._receipt_verified_at: Optional[float] = None

    # Public interface

    def step(self, observation: Observation, now: float) -> Action:
        """Plan the next action from a new capture."""
        if self._stop:
            return self._stop
        self._planned = None
        halt = self._admit(observation, now, strict=False)
        if halt:
            return halt
        action = self._plan(observation, now)
        if action.kind == "input":
            self._planned = (action, observation)
        return action

    def confirm(self, action: Action, observation: Observation, now: float) -> Action:
        """Check a new capture immediately before input.

        Return the same action only when the capture is fresh and matches
        the planned capture in every field except its ID and time.
        Otherwise stop without input.
        """
        if self._stop:
            return self._stop
        planned, self._planned = self._planned, None
        if planned is None or planned[0] != action:
            return self._halt("blocked", "unplanned_input")
        halt = self._admit(observation, now, strict=True)
        if halt:
            return halt
        before = planned[1]
        if replace(observation, capture_id=before.capture_id, captured_at=before.captured_at) != before:
            return self._halt("blocked", "state_changed_before_input")
        self._confirmed = (action, observation)
        return action

    def record_input(self, action: Action, *, delivered: bool) -> Optional[Action]:
        """Record one actual send attempt. Return a stop action if the run must end.

        A failed send is uncertain delivery. The driver never repeats it.
        """
        if not isinstance(action, Action) or action.kind != "input":
            raise ValueError("record_input needs an input action")
        confirmed, self._confirmed = self._confirmed, None
        self._inputs += 1
        at = self._last_now
        if action.purpose == "usage":
            self._usage_requested_at = at
        elif action.purpose == "scroll" and confirmed and confirmed[0] == action:
            self._scrolled_tokens.add(confirmed[1].state_token)
        elif action.purpose == "close_usage":
            self._close_sent = True
            self._usage_closed = bool(delivered)
        elif action.purpose == "prompt":
            self._prompt_attempted = True
            self._prompt_attempted_at = at
        if not delivered:
            if action.purpose == "prompt":
                return self._halt("pending", "prompt_delivery_uncertain")
            return self._halt("blocked", "input_delivery_uncertain")
        return None

    def result(self) -> Result:
        stop = self._stop
        last = self._last_observation
        return Result(
            phase=(stop.phase or "blocked") if stop else "pending",
            reason=stop.reason if stop else "in_progress",
            observation_count=self._observations,
            input_count=self._inputs,
            trust_verified=self._trust,
            usage_verified=self._allowance,
            credits_off=self._credits_off,
            usage_closed=self._usage_closed,
            prompt_attempted=self._prompt_attempted,
            receipt_verified=self._receipt_verified_at is not None,
            prompt_digest=self.config.prompt_digest,
            expected_model=self.config.expected_model,
            expected_effort=self.config.expected_effort,
            observed_model=self._observed_model,
            observed_effort=self._observed_effort,
            last_state=last.state if last else None,
            last_capture_id=last.capture_id if last else None,
            usage_requested_at=self._usage_requested_at,
            usage_verified_at=self._usage_verified_at,
            prompt_attempted_at=self._prompt_attempted_at,
            receipt_verified_at=self._receipt_verified_at,
        )

    # Checks shared by step and confirm

    def _precheck(self, now: float) -> Optional[Action]:
        """Check the clock, deadlines and observation cap before a capture."""
        if self._stop:
            return self._stop
        halt = self._check_clock(now)
        if halt:
            return halt
        if self._observations >= self.config.max_observations:
            return self._halt(self._unfinished(), "observation_cap")
        return None

    def _admit(self, obs: Observation, now: float, *, strict: bool) -> Optional[Action]:
        halt = self._precheck(now)
        if halt:
            return halt
        self._observations += 1
        cfg = self.config
        if (not isinstance(obs, Observation) or obs.state not in STATES
                or not isinstance(obs.capture_id, str) or not obs.capture_id
                or not isinstance(obs.state_token, str) or not obs.state_token):
            return self._halt("blocked", "invalid_observation")
        if obs.session_id != cfg.session_id:
            return self._halt("blocked", "session_mismatch")
        if obs.workspace != cfg.workspace:
            return self._halt("blocked", "workspace_mismatch")
        repeated = obs.capture_id in self._seen_captures
        self._seen_captures.add(obs.capture_id)
        stale = (repeated or not _finite(obs.captured_at) or obs.captured_at > now
                 or now - obs.captured_at > cfg.max_capture_age
                 or (self._last_captured_at is not None and obs.captured_at < self._last_captured_at))
        if stale:
            if strict:
                return self._halt("blocked", "stale_capture")
            return self._observe("stale_capture", now)
        self._last_captured_at = obs.captured_at
        self._last_observation = obs
        return None

    def _check_clock(self, now: float) -> Optional[Action]:
        if not _finite(now):
            return self._halt("blocked", "invalid_clock")
        if self._last_now is not None and now < self._last_now:
            return self._halt("blocked", "clock_regressed")
        self._last_now = now
        passed = [(getattr(self.config, name), name) for name in DEADLINES
                  if now >= getattr(self.config, name)]
        if passed:
            return self._halt("expired", f"{min(passed)[1]}_passed")
        return None

    # Transition rules

    def _plan(self, obs: Observation, now: float) -> Action:
        cfg = self.config
        state = obs.state
        if state in _BLOCKING_STATES:
            return self._halt("blocked", _BLOCKING_STATES[state])
        if state == "receipt":
            if not self._prompt_attempted:
                return self._halt("blocked", "unexpected_receipt")
            if obs.receipt_digest is None:
                return self._observe("receipt_unbound", now)
            if obs.receipt_digest != cfg.prompt_digest:
                return self._halt("blocked", "receipt_mismatch")
            self._receipt_verified_at = now
            return self._halt("complete", "receipt_verified")
        if self._prompt_attempted:
            return self._observe("receipt_pending", now)
        if state == "busy":
            return self._halt("blocked", "unexpected_busy")
        if cfg.usage_policy == "subscription_only" and state in ("idle", "ready"):
            return self._plan_ready(obs)
        if state in ("usage_loading", "usage") and self._usage_requested_at is None:
            return self._halt("blocked", "usage_not_requested")
        if state == "usage_loading":
            return self._observe("usage_loading", now)
        if state == "usage":
            return self._plan_usage(obs, now)
        if state == "idle":
            if obs.trust_verified is not True:
                return self._halt("blocked", "trust_unverified")
            self._trust = True
            if self._usage_requested_at is None:
                return self._input("usage", cfg.usage_input, "usage_required")
            return self._observe("awaiting_usage", now)
        return self._plan_ready(obs)

    def _plan_usage(self, obs: Observation, now: float) -> Action:
        cfg = self.config
        self._allowance, self._credits_off = obs.usage_verified, obs.credits_off
        if obs.credits_off is False:
            return self._halt("blocked", "credits_enabled")
        if obs.usage_verified is False:
            return self._halt("blocked", "allowance_unavailable")
        if obs.usage_verified is True and obs.credits_off is True:
            if self._usage_verified_at is None:
                self._usage_verified_at = now
            if self._close_sent:
                return self._halt("blocked", "usage_not_closed")
            if cfg.close_usage_input is None:
                return self._halt("blocked", "close_unsupported")
            return self._input("close_usage", cfg.close_usage_input, "usage_verified")
        if cfg.scroll_input is None or obs.state_token in self._scrolled_tokens:
            return self._halt("blocked", "usage_incomplete")
        return self._input("scroll", cfg.scroll_input, "usage_incomplete")

    def _plan_ready(self, obs: Observation) -> Action:
        cfg = self.config
        if cfg.usage_policy == "strict" and not self._usage_closed:
            return self._halt("blocked", "usage_not_verified")
        if cfg.usage_policy == "subscription_only" and obs.subscription_verified is not True:
            return self._halt("blocked", "subscription_unverified")
        self._trust = obs.trust_verified
        self._allowance, self._credits_off = obs.usage_verified, obs.credits_off
        self._observed_model, self._observed_effort = obs.observed_model, obs.observed_effort
        if obs.trust_verified is not True:
            return self._halt("blocked", "trust_unverified")
        if cfg.usage_policy == "strict" and obs.usage_verified is not True:
            reason = "allowance_unavailable" if obs.usage_verified is False else "allowance_unverified"
            return self._halt("blocked", reason)
        if obs.credits_off is False or (cfg.usage_policy == "strict" and obs.credits_off is not True):
            return self._halt("blocked", "credits_enabled" if obs.credits_off is False else "credits_unverified")
        if obs.observed_model != cfg.expected_model:
            return self._halt("blocked", "model_mismatch")
        if obs.observed_effort != cfg.expected_effort:
            return self._halt("blocked", "effort_mismatch")
        return self._input("prompt", cfg.prompt_pointer, "gates_clear")

    # Action builders

    def _input(self, purpose: str, payload: str, reason: str) -> Action:
        if self._inputs >= self.config.max_inputs:
            return self._halt("blocked", "input_cap")
        return Action(kind="input", reason=reason, purpose=purpose, payload=payload)

    def _observe(self, reason: str, now: float) -> Action:
        return Action(kind="observe", reason=reason, wait=self._wait(now))

    def _wait(self, now: float) -> float:
        if not _finite(now):
            return 0.0
        remaining = min(getattr(self.config, name) for name in DEADLINES) - now
        return max(0.0, min(self.config.poll_interval, remaining))

    def _unfinished(self) -> str:
        return "pending" if self._prompt_attempted else "blocked"

    def _halt(self, phase: str, reason: str) -> Action:
        self._stop = Action(kind="stop", reason=reason, phase=phase)
        return self._stop


def run(adapter: Adapter, config: Config, clock: Callable[[], float],
        sleep: Callable[[float], None], *, prompt_attempted: bool = False) -> Result:
    """Drive one startup to a stop and return its result.

    Each loop takes at least one capture, so ``max_observations`` bounds the
    loop. An adapter error during capture stops the run. An error during
    send is an uncertain delivery and also stops the run.
    """
    driver = Driver(config, prompt_attempted=prompt_attempted)

    def capture() -> Optional[Observation]:
        if driver._precheck(clock()):
            return None
        try:
            return adapter.capture()
        except Exception:
            driver._halt(driver._unfinished(), "capture_failed")
            return None

    while True:
        observation = capture()
        if observation is None:
            break
        action = driver.step(observation, clock())
        if action.kind == "stop":
            break
        if action.kind == "observe":
            sleep(action.wait)
            continue
        fresh = capture()
        if fresh is None:
            break
        action = driver.confirm(action, fresh, clock())
        if action.kind == "stop":
            break
        try:
            adapter.send(action)
            delivered = True
        except Exception:
            delivered = False
        if driver.record_input(action, delivered=delivered):
            break
        sleep(driver._wait(clock()))
    return driver.result()
