"""Scope, resource, and destination drift detector for innovation 2.

This module consumes an AuthorizationPathProfile from innovation 1 and reports
missing path segments, high violation rate, path-risk hits, and semantic drift
signals. It does not build or mutate the Personal Authorization Graph.
"""

from __future__ import annotations

from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    AuthorizationPathProfile,
)
from ltam.innovation_2_hybrid_enforcement.policy_config import StaticPolicyConfig
from ltam.innovation_2_hybrid_enforcement.schemas import (
    DecisionAction,
    FindingSeverity,
    PolicyFinding,
)


class DriftDetector:
    """Detect whether a candidate action deviates from historical graph paths."""

    def __init__(self, config: StaticPolicyConfig | None = None) -> None:
        """Create a detector with optional static policy thresholds."""
        self.config = config or StaticPolicyConfig()

    def detect(self, profile: AuthorizationPathProfile | None) -> list[PolicyFinding]:
        """Return drift findings for an optional authorization profile."""
        if profile is None:
            return [
                self._finding(
                    code="missing_authorization_profile",
                    action=DecisionAction.REQUIRE_CONFIRM,
                    severity=FindingSeverity.MEDIUM,
                    risk_score=self.config.thresholds.unknown_path_confirm_score,
                    message="no authorization profile available for candidate action",
                )
            ]
        findings: list[PolicyFinding] = []
        findings.extend(self._missing_edge_findings(profile))
        findings.extend(self._path_risk_findings(profile))
        findings.extend(self._violation_rate_findings(profile))
        return findings

    def _missing_edge_findings(
        self,
        profile: AuthorizationPathProfile,
    ) -> list[PolicyFinding]:
        """Return findings for unseen path segments."""
        if not profile.missing_edge_types:
            return []
        risk_score = self._missing_edge_score(profile.missing_edge_types)
        return [
            self._finding(
                code="missing_authorization_path_edges",
                action=DecisionAction.REQUIRE_CONFIRM,
                severity=FindingSeverity.MEDIUM,
                risk_score=risk_score,
                message="candidate action contains graph edges not seen in history",
                metadata={"missing_edge_types": profile.missing_edge_types},
            )
        ]

    def _path_risk_findings(self, profile: AuthorizationPathProfile) -> list[PolicyFinding]:
        """Return findings for path-risk evidence hits."""
        if profile.path_risk_hit_count == 0:
            return []
        refs = tuple(
            ref
            for edge in profile.path_risk_hits
            for ref in edge.evidence_refs[:3]
        )
        return [
            self._finding(
                code="authorization_profile_path_risk",
                action=DecisionAction.DENY,
                severity=FindingSeverity.HIGH,
                risk_score=85,
                message="candidate path shares evidence with historical path-risk edges",
                evidence_refs=refs,
                metadata={"path_risk_hit_count": profile.path_risk_hit_count},
            )
        ]

    def _violation_rate_findings(
        self,
        profile: AuthorizationPathProfile,
    ) -> list[PolicyFinding]:
        """Return findings for high historical violation rate."""
        if profile.violation_rate < self.config.thresholds.high_violation_rate:
            return []
        action = self._violation_rate_action(profile)
        return [
            self._finding(
                code="high_authorization_profile_violation_rate",
                action=action,
                severity=FindingSeverity.HIGH,
                risk_score=75,
                message="candidate path has high historical violation rate",
                metadata={"violation_rate": profile.violation_rate},
            )
        ]

    def _violation_rate_action(self, profile: AuthorizationPathProfile) -> DecisionAction:
        """Return confirm for mixed paths and deny only for dominant violations."""
        if profile.violation_rate >= 0.8 and profile.violation_count > profile.normal_count:
            return DecisionAction.DENY
        return DecisionAction.REQUIRE_CONFIRM

    def _missing_edge_score(self, missing_edge_types: list[str]) -> int:
        """Return a drift score based on missing edge semantics."""
        critical = {"action_resource", "resource_destination"}
        if critical.intersection(missing_edge_types):
            return 45
        return self.config.thresholds.unknown_path_confirm_score

    def _finding(
        self,
        code: str,
        action: DecisionAction,
        severity: FindingSeverity,
        risk_score: int,
        message: str,
        evidence_refs: tuple[str, ...] = (),
        metadata: dict[str, object] | None = None,
    ) -> PolicyFinding:
        """Create a drift-detector finding."""
        return PolicyFinding(
            source="drift_detector",
            code=code,
            action=action,
            severity=severity,
            risk_score=risk_score,
            message=message,
            evidence_refs=evidence_refs,
            metadata=dict(metadata or {}),
        )
