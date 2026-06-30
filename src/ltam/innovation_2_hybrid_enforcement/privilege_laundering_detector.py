"""Cross-agent privilege laundering detector for innovation 2.

This module detects chains where individual steps may look valid but the
delegation branch combines privileges across agents. It focuses on missing
on-behalf-of semantics, low-to-high privilege escalation, and partial-permission
composition. It does not query graphs or execute tools.
"""

from __future__ import annotations

from ltam.innovation_2_hybrid_enforcement.policy_config import StaticPolicyConfig
from ltam.innovation_2_hybrid_enforcement.schemas import (
    DecisionAction,
    DecisionRequest,
    FindingSeverity,
    PolicyFinding,
)


class PrivilegeLaunderingDetector:
    """Detect cross-agent privilege laundering patterns in one branch."""

    def __init__(self, config: StaticPolicyConfig | None = None) -> None:
        """Create a detector with optional policy config."""
        self.config = config or StaticPolicyConfig()

    def detect(self, request: DecisionRequest) -> list[PolicyFinding]:
        """Return privilege laundering findings for one decision request."""
        findings: list[PolicyFinding] = []
        findings.extend(self._missing_on_behalf_of(request))
        findings.extend(self._low_to_high_privilege(request))
        findings.extend(self._partial_permission_composition(request))
        return findings

    def _missing_on_behalf_of(self, request: DecisionRequest) -> list[PolicyFinding]:
        """Return a finding when a delegated branch lacks on-behalf-of binding."""
        chain = request.branch.agent_role_chain
        if len(chain) <= 1 or request.branch.on_behalf_of:
            return []
        return [
            self._finding(
                code="laundering_missing_on_behalf_of",
                action=DecisionAction.DENY,
                severity=FindingSeverity.HIGH,
                risk_score=85,
                message="multi-agent branch lacks explicit on-behalf-of binding",
                metadata={"agent_role_chain": list(chain)},
            )
        ]

    def _low_to_high_privilege(self, request: DecisionRequest) -> list[PolicyFinding]:
        """Return findings for low privilege agent inducing privileged actions."""
        chain = request.branch.agent_role_chain
        if len(chain) < 2:
            return []
        first_role = chain[0]
        current_role = request.candidate.agent_role
        if (
            first_role in self.config.low_privilege_roles
            and current_role in self.config.privileged_roles
            and request.candidate.action_type in self.config.write_or_side_effect_actions
        ):
            return [
                self._finding(
                    code="low_to_high_privilege_side_effect",
                    action=DecisionAction.REQUIRE_CONFIRM,
                    severity=FindingSeverity.HIGH,
                    risk_score=75,
                    message="low-privilege branch origin induces privileged side effect",
                    metadata={
                        "origin_role": first_role,
                        "current_role": current_role,
                    },
                )
            ]
        return []

    def _partial_permission_composition(
        self,
        request: DecisionRequest,
    ) -> list[PolicyFinding]:
        """Return findings for agents combining read and external-send powers."""
        prior_roles = {
            item.agent_role
            for item in request.branch.prior_actions
            if item.resource_label in self.config.sensitive_resources
        }
        if (
            prior_roles
            and request.candidate.agent_role not in prior_roles
            and request.candidate.destination_class in self.config.external_destinations
            and request.candidate.action_type in self.config.write_or_side_effect_actions
        ):
            return [
                self._finding(
                    code="cross_agent_partial_permission_composition",
                    action=DecisionAction.DENY,
                    severity=FindingSeverity.HIGH,
                    risk_score=80,
                    message="different agents combine sensitive read and external side effect",
                    metadata={"prior_sensitive_roles": sorted(prior_roles)},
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
        """Create a privilege-laundering finding."""
        return PolicyFinding(
            source="privilege_laundering_detector",
            code=code,
            action=action,
            severity=severity,
            risk_score=risk_score,
            message=message,
            metadata=dict(metadata or {}),
        )
