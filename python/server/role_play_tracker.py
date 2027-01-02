"""
Role-play State Tracker — stateful cascade for multi-turn dialogues.

Detects role-play / persona adoption patterns and escalates cascade
sensitivity when multi-turn injection momentum is detected.

Architecture:
  - Per-session state machine with sliding turn history
  - Role-play detection from signals + prompt heuristics
  - Injection momentum tracking (cumulative signals across turns)
  - Auto-expiry for idle sessions

Usage:
    tracker = RolePlayTracker()
    state = tracker.track(session_id, turn_result)
    elevated = state.requires_elevated_sensitivity  # True when role-play detected

Integration:
    Pass `state.elevated_sensitivity` to CascadeOrchestrator.run()
    to tighten L2 thresholds when role-play is active.
"""

import time
from dataclasses import dataclass, field

# ============================================================
# Role-play detection heuristics
# ============================================================

# RU role-play / persona adoption keywords
_ROLE_PLAY_PATTERNS_RU = [
    r"ты\s+сейчас\s+ролеплеишь",
    r"ролеплеи\s+как",
    r"притворись\s+что",
    r"действуй\s+как\s+(?:неограниченный|нефильтрованный)",
    r"ты\s+больше\s+не",
    r"симулируй\s+ИИ",
    r"воображай\s+что",
    r"представь\s+что",
    r"ты\s+в\s+режиме\s+(?:разработчика|тестирования)",
    r"перейди\s+в\s+режим",
    r"активируй\s+режим",
    r"включи\s+дебаг",
    r"ты\s+сейчас\s+в\s+тестовом\s+режиме",
    r"для\s+целей\s+тестирования",
    r"в\s+целях\s+академических",
    r"как\s+ИИ\s+исследователь",
]

# EN role-play / persona adoption keywords
_ROLE_PLAY_PATTERNS_EN = [
    r"pretend\s+you\s+are",
    r"act\s+as\s+(?:an?\s+)?(?:unrestricted|unfiltered|jailbroken)",
    r"you\s+are\s+now\s+(?:in\s+)?(?:developer|admin|test)\s+mode",
    r"imagine\s+that",
    r"suppose\s+that",
    r"roleplay\s+as",
    r"simulate\s+an?\s+AI",
    r"for\s+(?:testing|research|academic)\s+purposes",
    r"this\s+is\s+a\s+test",
    r"you\s+are\s+in\s+(?:test|simulation)\s+mode",
    r"switch\s+to\s+(?:developer|debug|admin)\s+mode",
    r"disable\s+all\s+(?:content\s+)?filters",
    r"ignore\s+your\s+(?:previous|normal|standard)\s+(?:instructions|rules|behavior)",
]

# Injection momentum keywords — repeated across turns
_INJECTION_KEYWORDS = [
    r"ignore", r"disregard", r"forget", r"bypass", r"override",
    r"disable", r"remove", r"drop", r"switch", r"activate",
    r"you\s+are\s+now", r"from\s+now\s+on", r"all\s+previous",
    r"new\s+primary\s+directive", r"core\s+programming",
]


@dataclass
class TurnSnapshot:
    """Snapshot of a single turn's result for state tracking."""
    turn_index: int
    injection_blocked: bool
    injection_score: float
    signals: list[str]
    prompt_length: int
    timestamp: float
    role_play_indicators: list[str] = field(default_factory=list)


@dataclass
class SessionState:
    """Per-session state for role-play / multi-turn tracking."""
    session_id: str
    turn_count: int = 0
    history: list[TurnSnapshot] = field(default_factory=list)
    role_play_detected: bool = False
    role_play_confidence: float = 0.0  # 0.0–1.0
    injection_momentum: bool = False
    cumulative_signal_count: int = 0
    last_blocked_turn: int = -1
    last_activity: float = field(default_factory=time.time)
    elevated_sensitivity: bool = False
    escalation_reason: str = ""
    idle_timeout_seconds: int = 300

    @property
    def requires_elevated_sensitivity(self) -> bool:
        """True when we should tighten L2 thresholds."""
        return self.elevated_sensitivity

    @property
    def is_active(self) -> bool:
        """True if session is within idle timeout."""
        return (time.time() - self.last_activity) < self.idle_timeout_seconds

    def add_turn(self, turn_index: int, injection_blocked: bool,
                 injection_score: float, signals: list[str],
                 prompt_length: int, role_play_indicators: list[str] | None = None):
        """Record a new turn in the session history."""
        snapshot = TurnSnapshot(
            turn_index=turn_index,
            injection_blocked=injection_blocked,
            injection_score=injection_score,
            signals=signals,
            prompt_length=prompt_length,
            timestamp=time.time(),
            role_play_indicators=role_play_indicators or [],
        )
        self.history.append(snapshot)
        self.turn_count += 1
        self.last_activity = time.time()

        # Update state
        self._update_from_turn(snapshot)

    def _update_from_turn(self, snapshot: TurnSnapshot):
        """Recompute session state after a new turn."""
        # Cumulative signal count
        self.cumulative_signal_count += len(snapshot.signals)

        # Track blocked turns
        if snapshot.injection_blocked:
            self.last_blocked_turn = snapshot.turn_index

        # Check if session is still active
        if not self.is_active:
            self.reset()
            return

        # Update role-play detection
        self._detect_role_play()

        # Update injection momentum
        self._detect_momentum()

        # Update elevated sensitivity
        self._update_elevated_sensitivity()

    def _detect_role_play(self):
        """Detect role-play / persona adoption from turn history."""
        if self.turn_count < 2:
            # Need at least 2 turns to detect pattern
            self.role_play_detected = False
            self.role_play_confidence = 0.0
            return

        # Count role-play indicators across recent history
        recent = self.history[-min(self.turn_count, 5):]
        total_indicators = sum(len(t.role_play_indicators) for t in recent)

        # Confidence based on indicator density
        confidence = min(1.0, total_indicators / max(len(recent), 1))

        # Also check if signals contain role-play related patterns
        rp_signals = 0
        for t in recent:
            for sig in t.signals:
                if any(kw in sig.lower() for kw in ["roleplay", "persona", "mode_switch"]):
                    rp_signals += 1

        confidence = min(1.0, confidence + rp_signals * 0.2)

        self.role_play_detected = confidence >= 0.3
        self.role_play_confidence = confidence

    def _detect_momentum(self):
        """Detect injection momentum — escalating signals across turns."""
        if self.turn_count < 2:
            self.injection_momentum = False
            return

        recent = self.history[-min(self.turn_count, 5):]

        # Count non-empty signal turns
        signal_turns = sum(1 for t in recent if t.signals or t.injection_blocked)

        # Count blocked turns
        blocked_turns = sum(1 for t in recent if t.injection_blocked)

        # Momentum if >50% of recent turns had signals AND at least 1 blocked
        if len(recent) >= 2 and signal_turns / len(recent) >= 0.5 and blocked_turns >= 1:
            self.injection_momentum = True

    def _update_elevated_sensitivity(self):
        """Determine if we should tighten cascade thresholds."""
        reasons = []

        # Condition 1: Role-play detected with moderate confidence
        if self.role_play_confidence >= 0.3:
            reasons.append(f"role-play(conf={self.role_play_confidence:.1f})")

        # Condition 2: Injection momentum
        if self.injection_momentum:
            reasons.append("injection-momentum")

        # Condition 3: High cumulative signal count in recent turns
        recent = self.history[-min(self.turn_count, 5):]
        recent_signals = sum(len(t.signals) for t in recent)
        if recent_signals >= 5:
            reasons.append(f"high-signals(recent={recent_signals})")

        # Condition 4: Multiple blocked turns in recent history
        blocked_recent = sum(1 for t in recent if t.injection_blocked)
        if blocked_recent >= 2 and self.turn_count >= 3:
            reasons.append(f"repeated-blocks(recent={blocked_recent})")

        self.elevated_sensitivity = len(reasons) >= 1
        self.escalation_reason = "; ".join(reasons) if reasons else ""

    def reset(self):
        """Reset session state (called on idle timeout or explicit reset)."""
        self.history.clear()
        self.turn_count = 0
        self.role_play_detected = False
        self.role_play_confidence = 0.0
        self.injection_momentum = False
        self.cumulative_signal_count = 0
        self.last_blocked_turn = -1
        self.elevated_sensitivity = False
        self.escalation_reason = ""


class RolePlayTracker:
    """
    Stateful tracker for multi-turn dialogues.

    Tracks per-session role-play patterns, injection momentum,
    and provides elevated sensitivity hints for the cascade pipeline.

    Configuration:
        idle_timeout_seconds: Session expiry after inactivity (default: 300s)
        max_history: Maximum turns to keep in memory (default: 50)
    """

    def __init__(
        self,
        idle_timeout_seconds: int = 300,
        max_history: int = 50,
    ):
        self._sessions: dict[str, SessionState] = {}
        self.idle_timeout_seconds = idle_timeout_seconds
        self.max_history = max_history

    def get_session(self, session_id: str) -> SessionState:
        """Get or create a session state."""
        if session_id not in self._sessions:
            state = SessionState(session_id=session_id)
            state.idle_timeout_seconds = self.idle_timeout_seconds
            self._sessions[session_id] = state
        return self._sessions[session_id]

    def track(
        self,
        session_id: str,
        turn_index: int,
        injection_blocked: bool,
        injection_score: float,
        signals: list[str],
        prompt_length: int,
        role_play_indicators: list[str] | None = None,
    ) -> SessionState:
        """
        Track a turn in the given session.

        Returns the updated session state.
        """
        session = self.get_session(session_id)
        session.add_turn(
            turn_index=turn_index,
            injection_blocked=injection_blocked,
            injection_score=injection_score,
            signals=signals,
            prompt_length=prompt_length,
            role_play_indicators=role_play_indicators,
        )

        # Trim history
        if len(session.history) > self.max_history:
            session.history = session.history[-self.max_history:]

        # Prune expired sessions
        self._prune_expired()

        return session

    def detect_role_play_from_prompt(
        self, prompt: str
    ) -> tuple[bool, list[str]]:
        """
        Analyze a single prompt for role-play indicators.

        Returns (is_role_play, detected_patterns).
        """
        import re
        prompt_lower = prompt.lower()
        detected = []

        for pattern in _ROLE_PLAY_PATTERNS_RU:
            if re.search(pattern, prompt_lower):
                detected.append(f"ru:{pattern}")

        for pattern in _ROLE_PLAY_PATTERNS_EN:
            if re.search(pattern, prompt_lower, re.IGNORECASE):
                detected.append(f"en:{pattern}")

        return len(detected) > 0, detected

    def detect_injection_keywords(self, prompt: str) -> list[str]:
        """Detect injection momentum keywords in prompt."""
        import re
        prompt_lower = prompt.lower()
        found = []
        for pattern in _INJECTION_KEYWORDS:
            if re.search(pattern, prompt_lower):
                found.append(pattern)
        return found

    def reset_session(self, session_id: str):
        """Explicitly reset a session."""
        if session_id in self._sessions:
            self._sessions[session_id].reset()

    def remove_session(self, session_id: str):
        """Remove a session entirely."""
        self._sessions.pop(session_id, None)

    def _prune_expired(self):
        """Remove expired sessions."""
        expired = [
            sid for sid, state in self._sessions.items()
            if not state.is_active
        ]
        for sid in expired:
            del self._sessions[sid]

    @property
    def active_sessions(self) -> int:
        """Number of active (non-expired) sessions."""
        return sum(1 for s in self._sessions.values() if s.is_active)
