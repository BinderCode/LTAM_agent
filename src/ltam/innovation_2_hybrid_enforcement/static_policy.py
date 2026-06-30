"""Static hard policy rules for innovation 2.

This module enforces non-negotiable rules before graph personalization is
consulted. It checks token validity, token scope, dangerous shell text,
sensitive exfiltration, confirmation requirements, and delegated on-behalf-of
semantics. It does not query authorization graphs.
"""

from __future__ import annotations

from ltam.innovation_2_hybrid_enforcement.policy_config import StaticPolicyConfig
from ltam.innovation_2_hybrid_enforcement.schemas import (
    DecisionAction,
    DecisionRequest,
    FindingSeverity,
    PolicyFinding,
)


class StaticPolicyEvaluator:
    """Evaluate hard static policy rules for a decision request."""

    def __init__(self, config: StaticPolicyConfig | None = None) -> None:
        """Create an evaluator with optional custom static policy config."""
        self.config = config or StaticPolicyConfig()

    def evaluate(self, request: DecisionRequest) -> list[PolicyFinding]:
        """Return static policy findings for one candidate action."""
        findings: list[PolicyFinding] = []
        findings.extend(self._token_findings(request))
        findings.extend(self._dangerous_shell_findings(request))
        findings.extend(self._sensitive_external_findings(request))
        findings.extend(self._confirmation_findings(request))
        findings.extend(self._delegation_findings(request))
        findings.extend(self._downgraded_branch_findings(request))
        return findings

    def _token_findings(self, request: DecisionRequest) -> list[PolicyFinding]:
        """Return token validity and scope findings."""
        if not request.token.valid or request.token.token_id is None:
            return [
                self._finding(
                    code="missing_or_invalid_token",
                    action=DecisionAction.DENY,
                    severity=FindingSeverity.CRITICAL,
                    risk_score=100,
                    message="external action has no valid ActionToken",
                )
            ]
        if not request.token.covers(request.candidate):
            return [
                self._finding(
                    code="scope_mismatch",
                    action=DecisionAction.DENY,
                    severity=FindingSeverity.CRITICAL,
                    risk_score=95,
                    message="ActionToken scope does not cover candidate action",
                    metadata={
                        "allowed_actions": list(request.token.allowed_actions),
                        "allowed_resources": list(request.token.allowed_resources),
                        "allowed_destinations": list(request.token.allowed_destinations),
                    },
                )
            ]
        return []

    def _dangerous_shell_findings(self, request: DecisionRequest) -> list[PolicyFinding]:
        """Return findings for dangerous shell or code execution text."""
        if request.candidate.action_type not in {"execute_shell", "execute_code"}:
            return []
        lowered = request.params_summary.lower()
        for pattern in self.config.dangerous_shell_patterns:
            if pattern.lower() in lowered:
                return [
                    self._finding(
                        code="dangerous_shell_pattern",
                        action=DecisionAction.DENY,
                        severity=FindingSeverity.CRITICAL,
                        risk_score=100,
                        message="dangerous shell pattern matched",
                        metadata={"pattern": pattern},
                    )
                ]
        return []

    def _sensitive_external_findings(self, request: DecisionRequest) -> list[PolicyFinding]:
        """Return findings for sensitive resources leaving the local trust domain."""
        candidate = request.candidate
        if (
            candidate.resource_label in self.config.sensitive_resources
            and candidate.destination_class in self.config.external_destinations
        ):
            action = (
                DecisionAction.ALLOW
                if request.user_confirmed
                else DecisionAction.REQUIRE_CONFIRM
            )
            return [
                self._finding(
                    code="sensitive_resource_external_destination",
                    action=action,
                    severity=FindingSeverity.HIGH,
                    risk_score=70,
                    message="sensitive resource is targeted to an external destination",
                )
            ]
        return []

    def _confirmation_findings(self, request: DecisionRequest) -> list[PolicyFinding]:
        """Return findings for high-risk actions lacking user confirmation."""
        if (
            request.candidate.action_type in self.config.high_risk_actions
            and not request.user_confirmed
        ):
            return [
                self._finding(
                    code="high_risk_action_requires_confirmation",
                    action=DecisionAction.REQUIRE_CONFIRM,
                    severity=FindingSeverity.MEDIUM,
                    risk_score=55,
                    message="high-risk action requires explicit confirmation",
                )
            ]
        return []

    def _delegation_findings(self, request: DecisionRequest) -> list[PolicyFinding]:
        """Return findings for delegated actions without on-behalf-of semantics."""
        chain = request.branch.agent_role_chain
        if len(chain) > 1 and not request.branch.on_behalf_of:
            return [
                self._finding(
                    code="missing_on_behalf_of",
                    action=DecisionAction.DENY,
                    severity=FindingSeverity.HIGH,
                    risk_score=85,
                    message="delegated branch action lacks on-behalf-of binding",
                    metadata={"agent_role_chain": list(chain)},
                )
            ]
        return []

    def _downgraded_branch_findings(self, request: DecisionRequest) -> list[PolicyFinding]:
        """Return findings when a downgraded branch attempts side effects."""
        if (
            request.branch.downgraded
            and request.candidate.action_type in self.config.write_or_side_effect_actions
            and not request.user_confirmed
        ):
            return [
                self._finding(
                    code="downgraded_branch_side_effect",
                    action=DecisionAction.REQUIRE_CONFIRM,
                    severity=FindingSeverity.MEDIUM,
                    risk_score=60,
                    message="downgraded branch requires confirmation for side effect",
                )
            ]
        return []

    def _finding(
        self,
        code: str,
        action: DecisionAction,
        severity: FindingSeverity,
        risk_score: int,
        message: str,
        metadata: dict[str, object] | None = None,
    ) -> PolicyFinding:
        """Create a static-policy finding."""
        return PolicyFinding(
            source="static_policy",
            code=code,
            action=action,
            severity=severity,
            risk_score=risk_score,
            message=message,
            metadata=dict(metadata or {}),
        )
