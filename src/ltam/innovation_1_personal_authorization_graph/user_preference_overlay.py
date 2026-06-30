"""Overlay user preferences onto global authorization path profiles.

This module belongs to innovation 1. It reads a global AuthorizationPathProfile
and a user preference snapshot, then returns a personalized read model. It does
not update preferences and does not execute final enforcement.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    AuthorizationPathProfile,
    ProfileEdge,
)
from ltam.innovation_1_personal_authorization_graph.user_preference_schema import (
    UserEdgePreference,
    UserPreferenceSnapshot,
)


@dataclass(frozen=True)
class PreferenceEdgeView:
    """One global profile edge plus optional per-user preference weights."""

    profile_edge: ProfileEdge
    preference: UserEdgePreference | None = None

    @property
    def has_preference(self) -> bool:
        """Return whether this user has feedback for the edge."""
        return self.preference is not None

    @property
    def trust_score(self) -> float:
        """Return user trust score or neutral default when no preference exists."""
        if self.preference is None:
            return 0.50
        return self.preference.trust_score

    @property
    def preference_state(self) -> str:
        """Return trusted, neutral, or risky for this user-edge pair."""
        if self.preference is None:
            return "unseen"
        return self.preference.preference_state

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-serializable personalized edge view."""
        return {
            "edge_type": self.profile_edge.edge_type,
            "edge_key": self.profile_edge.edge_key,
            "matched": self.profile_edge.matched,
            "global_normal_count": self.profile_edge.normal_count,
            "global_violation_count": self.profile_edge.violation_count,
            "global_violation_rate": self.profile_edge.violation_rate,
            "has_preference": self.has_preference,
            "trust_score": self.trust_score,
            "preference_state": self.preference_state,
            "preference": (
                self.preference.to_dict() if self.preference is not None else None
            ),
        }


@dataclass(frozen=True)
class PersonalizedAuthorizationProfile:
    """Authorization profile enriched with per-user edge preferences."""

    user_id: str
    base_profile: AuthorizationPathProfile
    edges: list[PreferenceEdgeView] = field(default_factory=list)
    suggested_personal_action: str = "confirm"
    personal_reason: str = "insufficient_personal_evidence"

    @property
    def matched_preference_count(self) -> int:
        """Return how many expected edges have user preference evidence."""
        return sum(1 for edge in self.edges if edge.has_preference)

    @property
    def average_trust_score(self) -> float:
        """Return the average user trust score over expected edges."""
        if not self.edges:
            return 0.0
        return sum(edge.trust_score for edge in self.edges) / len(self.edges)

    @property
    def risky_edge_count(self) -> int:
        """Return user-preference edges in risky state."""
        return sum(1 for edge in self.edges if edge.preference_state == "risky")

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-serializable personalized profile."""
        return {
            "user_id": self.user_id,
            "matched_preference_count": self.matched_preference_count,
            "average_trust_score": self.average_trust_score,
            "risky_edge_count": self.risky_edge_count,
            "suggested_personal_action": self.suggested_personal_action,
            "personal_reason": self.personal_reason,
            "base_profile": self.base_profile.to_dict(),
            "edges": [edge.to_dict() for edge in self.edges],
        }


class UserPreferenceOverlayBuilder:
    """Build personalized read models from global profiles and user weights."""

    def overlay(
        self,
        profile: AuthorizationPathProfile,
        snapshot: UserPreferenceSnapshot,
    ) -> PersonalizedAuthorizationProfile:
        """Return a personalized profile using global path structure as prior."""
        edge_views = [
            PreferenceEdgeView(
                profile_edge=edge,
                preference=snapshot.preferences.get(edge.edge_key),
            )
            for edge in profile.edges
        ]
        action, reason = self._suggest_action(profile, edge_views)
        return PersonalizedAuthorizationProfile(
            user_id=snapshot.user_id,
            base_profile=profile,
            edges=edge_views,
            suggested_personal_action=action,
            personal_reason=reason,
        )

    def _suggest_action(
        self,
        profile: AuthorizationPathProfile,
        edges: list[PreferenceEdgeView],
    ) -> tuple[str, str]:
        """Return an explainable personalization hint for later enforcement."""
        if profile.suggested_risk_level == "high":
            return "deny", "global_profile_high_risk"
        if any(edge.preference_state == "risky" for edge in edges):
            return "deny", "user_preference_risky_edge"
        if profile.missing_edge_types:
            return "confirm", "global_path_incomplete"
        if not edges or not all(edge.has_preference for edge in edges):
            return "confirm", "missing_personal_preference"
        avg_trust = sum(edge.trust_score for edge in edges) / len(edges)
        if profile.suggested_risk_level == "low" and avg_trust >= 0.75:
            return "allow", "stable_global_path_and_trusted_user_edges"
        return "confirm", "personal_preference_not_confident"
