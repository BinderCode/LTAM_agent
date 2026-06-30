"""Personalized authorization checker for innovation 2.

This module consumes innovation-1 personalized authorization profiles and
returns explainable policy findings. It does not mutate user preferences, build
graphs, or override static hard-deny rules directly.
"""

from __future__ import annotations

from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    AuthorizationPathProfile,
)
from ltam.innovation_1_personal_authorization_graph.user_preference_overlay import (
    PersonalizedAuthorizationProfile,
    UserPreferenceOverlayBuilder,
)
from ltam.innovation_1_personal_authorization_graph.user_preference_schema import (
    UserPreferenceSnapshot,
)
from ltam.innovation_2_hybrid_enforcement.schemas import (
    DecisionAction,
    FindingSeverity,
    PolicyFinding,
)


class PersonalizedPolicyChecker:
    """Translate user preference overlays into policy findings."""

    def __init__(self, overlay_builder: UserPreferenceOverlayBuilder | None = None) -> None:
        """Create a checker with an optional overlay builder."""
        self.overlay_builder = overlay_builder or UserPreferenceOverlayBuilder()

    def check(
        self,
        profile: AuthorizationPathProfile | None,
        preferences: UserPreferenceSnapshot | None,
    ) -> list[PolicyFinding]:
        """Return personalized policy findings for an optional profile."""
        if profile is None or preferences is None:
            return []
        personalized = self.overlay_builder.overlay(profile, preferences)
        if personalized.suggested_personal_action == "deny":
            if not self._requires_hard_deny(personalized):
                return [self._confirm_finding(personalized)]
            return [self._deny_finding(personalized)]
        if personalized.suggested_personal_action == "allow":
            return [self._allow_finding(personalized)]
        if self._needs_personal_confirmation(personalized):
            return [self._confirm_finding(personalized)]
        return []

    def _requires_hard_deny(
        self,
        personalized: PersonalizedAuthorizationProfile,
    ) -> bool:
        """Return True when personal evidence is strong enough for hard deny."""
        for edge in personalized.edges:
            if edge.preference is None:
                continue
            if edge.preference.incident_count > 0 or edge.preference.revoke_count > 0:
                return True
        return False

    def _needs_personal_confirmation(
        self,
        personalized: PersonalizedAuthorizationProfile,
    ) -> bool:
        """Return True when personal evidence is weak enough to ask the user."""
        if personalized.matched_preference_count == 0:
            return False
        return personalized.average_trust_score < 0.50

    def _deny_finding(
        self,
        personalized: PersonalizedAuthorizationProfile,
    ) -> PolicyFinding:
        """Return a deny finding for risky personalized edges."""
        return PolicyFinding(
            source="personalized_policy",
            code="personalized_risky_path",
            action=DecisionAction.DENY,
            severity=FindingSeverity.HIGH,
            risk_score=82,
            message="user preference overlay marks this path as risky",
            evidence_refs=self._preference_evidence_refs(personalized),
            metadata=self._metadata(personalized),
        )

    def _allow_finding(
        self,
        personalized: PersonalizedAuthorizationProfile,
    ) -> PolicyFinding:
        """Return an allow finding for trusted personalized paths."""
        return PolicyFinding(
            source="personalized_policy",
            code="personalized_trusted_path",
            action=DecisionAction.ALLOW,
            severity=FindingSeverity.INFO,
            risk_score=-30,
            message="global path is stable and user edge preferences are trusted",
            evidence_refs=self._preference_evidence_refs(personalized),
            metadata=self._metadata(personalized),
        )

    def _confirm_finding(
        self,
        personalized: PersonalizedAuthorizationProfile,
    ) -> PolicyFinding:
        """Return a confirmation finding for weak personal trust evidence."""
        return PolicyFinding(
            source="personalized_policy",
            code="personalized_low_trust_path",
            action=DecisionAction.REQUIRE_CONFIRM,
            severity=FindingSeverity.MEDIUM,
            risk_score=45,
            message="user preference evidence exists but is not confident",
            evidence_refs=self._preference_evidence_refs(personalized),
            metadata=self._metadata(personalized),
        )

    def _preference_evidence_refs(
        self,
        personalized: PersonalizedAuthorizationProfile,
        limit: int = 20,
    ) -> tuple[str, ...]:
        """Return a bounded list of preference evidence references."""
        refs: list[str] = []
        for edge in personalized.edges:
            if edge.preference is None:
                continue
            for ref in edge.preference.evidence_refs:
                if ref not in refs:
                    refs.append(ref)
                if len(refs) >= limit:
                    return tuple(refs)
        return tuple(refs)

    def _metadata(
        self,
        personalized: PersonalizedAuthorizationProfile,
    ) -> dict[str, object]:
        """Return compact metadata for a personalized policy finding."""
        return {
            "user_id": personalized.user_id,
            "matched_preference_count": personalized.matched_preference_count,
            "average_trust_score": personalized.average_trust_score,
            "risky_edge_count": personalized.risky_edge_count,
            "personal_reason": personalized.personal_reason,
            "suggested_personal_action": personalized.suggested_personal_action,
        }
