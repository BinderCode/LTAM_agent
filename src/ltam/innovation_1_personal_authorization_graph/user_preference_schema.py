"""User preference overlay schemas for authorization graph edges.

This module belongs to innovation 1. It stores only per-user preference
weights for global authorization graph edge keys. The global graph remains the
structure prior; this layer records confirmations, denials, revocations, and
incidents without duplicating the whole graph per user.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


PREFERENCE_SIGNALS = {"confirm", "deny", "revoke", "incident"}


class UserPreferenceError(ValueError):
    """Raised when a user preference record is malformed."""


@dataclass
class UserEdgePreference:
    """Per-user feedback statistics for one global graph edge."""

    user_id: str
    edge_key: str
    confirm_count: int = 0
    deny_count: int = 0
    revoke_count: int = 0
    incident_count: int = 0
    last_seen_ts: str | None = None
    evidence_refs: list[str] = field(default_factory=list)

    def observe(self, signal: str, event_id: str, timestamp: str) -> None:
        """Update this edge preference from one normalized feedback signal."""
        normalized = signal.strip().lower()
        if normalized not in PREFERENCE_SIGNALS:
            raise UserPreferenceError(f"unsupported preference signal: {signal}")
        if normalized == "confirm":
            self.confirm_count += 1
        elif normalized == "deny":
            self.deny_count += 1
        elif normalized == "revoke":
            self.revoke_count += 1
        else:
            self.incident_count += 1
        self.last_seen_ts = timestamp
        if event_id not in self.evidence_refs:
            self.evidence_refs.append(event_id)

    @property
    def positive_count(self) -> int:
        """Return user-positive observations for this edge."""
        return self.confirm_count

    @property
    def negative_count(self) -> int:
        """Return user-negative observations for this edge."""
        return self.deny_count + self.revoke_count + self.incident_count

    @property
    def total_feedback_count(self) -> int:
        """Return all feedback observations for this edge."""
        return self.positive_count + self.negative_count

    @property
    def trust_score(self) -> float:
        """Return a smoothed trust score in [0, 1] for this user-edge pair."""
        base = (self.confirm_count + 1) / (self.total_feedback_count + 2)
        penalty = (
            0.10 * self.deny_count
            + 0.15 * self.revoke_count
            + 0.20 * self.incident_count
        )
        return max(0.0, min(1.0, base - min(penalty, 0.70)))

    @property
    def preference_state(self) -> str:
        """Return a coarse state for explainable personalization."""
        if self.incident_count > 0 or self.revoke_count > 0:
            return "risky"
        if self.deny_count > 0 and self.trust_score < 0.45:
            return "risky"
        if self.confirm_count >= 3 and self.trust_score >= 0.75:
            return "trusted"
        return "neutral"

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable edge preference dictionary."""
        return {
            "user_id": self.user_id,
            "edge_key": self.edge_key,
            "confirm_count": self.confirm_count,
            "deny_count": self.deny_count,
            "revoke_count": self.revoke_count,
            "incident_count": self.incident_count,
            "last_seen_ts": self.last_seen_ts,
            "evidence_refs": list(self.evidence_refs),
            "trust_score": self.trust_score,
            "preference_state": self.preference_state,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "UserEdgePreference":
        """Build a user edge preference from a JSON-decoded dictionary."""
        return cls(
            user_id=str(data.get("user_id", "")),
            edge_key=str(data.get("edge_key", "")),
            confirm_count=int(data.get("confirm_count", 0)),
            deny_count=int(data.get("deny_count", 0)),
            revoke_count=int(data.get("revoke_count", 0)),
            incident_count=int(data.get("incident_count", 0)),
            last_seen_ts=data.get("last_seen_ts"),
            evidence_refs=list(data.get("evidence_refs") or []),
        )


@dataclass
class UserPreferenceSnapshot:
    """All per-edge preferences learned for one user."""

    user_id: str
    preferences: dict[str, UserEdgePreference] = field(default_factory=dict)

    def get_or_create(self, edge_key: str) -> UserEdgePreference:
        """Return an existing edge preference or create a neutral one."""
        preference = self.preferences.get(edge_key)
        if preference is None:
            preference = UserEdgePreference(user_id=self.user_id, edge_key=edge_key)
            self.preferences[edge_key] = preference
        return preference

    @property
    def edge_count(self) -> int:
        """Return how many graph edges have user preference statistics."""
        return len(self.preferences)

    @property
    def total_feedback_count(self) -> int:
        """Return feedback observations across all user edge preferences."""
        return sum(item.total_feedback_count for item in self.preferences.values())

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable user preference snapshot."""
        return {
            "user_id": self.user_id,
            "edge_count": self.edge_count,
            "total_feedback_count": self.total_feedback_count,
            "preferences": {
                edge_key: preference.to_dict()
                for edge_key, preference in sorted(self.preferences.items())
            },
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "UserPreferenceSnapshot":
        """Build a snapshot from a JSON-decoded dictionary."""
        user_id = str(data.get("user_id", ""))
        raw_preferences = data.get("preferences") or {}
        if not isinstance(raw_preferences, dict):
            raise UserPreferenceError("preferences must be an object")
        preferences = {
            edge_key: UserEdgePreference.from_dict(value)
            for edge_key, value in raw_preferences.items()
        }
        for edge_key, preference in preferences.items():
            if preference.user_id != user_id or preference.edge_key != edge_key:
                raise UserPreferenceError(f"preference key mismatch: {edge_key}")
        return cls(user_id=user_id, preferences=preferences)
