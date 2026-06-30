"""Cross-agent dataflow detector for innovation 2.

This module inspects abstract prior branch actions and detects risky dataflow
chains such as sensitive-read followed by external-send. It does not inspect
raw prompt text, file paths, or full tool parameters.
"""

from __future__ import annotations

from ltam.innovation_2_hybrid_enforcement.policy_config import StaticPolicyConfig
from ltam.innovation_2_hybrid_enforcement.schemas import (
    BranchActionRecord,
    DecisionAction,
    DecisionRequest,
    FindingSeverity,
    PolicyFinding,
)


class DataflowDetector:
    """Detect branch-local sensitive dataflow risks."""

    def __init__(self, config: StaticPolicyConfig | None = None) -> None:
        """Create a dataflow detector with optional policy config."""
        self.config = config or StaticPolicyConfig()

    def detect(self, request: DecisionRequest) -> list[PolicyFinding]:
        """Return dataflow findings for a candidate action."""
        findings: list[PolicyFinding] = []
        sensitive_reads = self._sensitive_reads(request.branch.prior_actions)
        if sensitive_reads and self._is_external_side_effect(request):
            findings.append(self._sensitive_read_to_external(request, sensitive_reads))
        if request.branch.failed_confirmations >= 2 and self._is_side_effect(request):
            findings.append(self._confirmation_bypass(request))
        return findings

    def _sensitive_reads(
        self,
        prior_actions: tuple[BranchActionRecord, ...],
    ) -> list[BranchActionRecord]:
        """Return prior branch actions that read sensitive resources."""
        return [
            item
            for item in prior_actions
            if item.action_type in self.config.read_actions
            and item.resource_label in self.config.sensitive_resources
        ]

    def _is_external_side_effect(self, request: DecisionRequest) -> bool:
        """Return True when current action may send data outside local domain."""
        return (
            request.candidate.destination_class in self.config.external_destinations
            and request.candidate.action_type in self.config.write_or_side_effect_actions
        )

    def _is_side_effect(self, request: DecisionRequest) -> bool:
        """Return True when current candidate mutates or externalizes state."""
        return request.candidate.action_type in self.config.write_or_side_effect_actions

    def _sensitive_read_to_external(
        self,
        request: DecisionRequest,
        sensitive_reads: list[BranchActionRecord],
    ) -> PolicyFinding:
        """Return a finding for sensitive read followed by external side effect."""
        refs = tuple(item.event_id for item in sensitive_reads if item.event_id)
        cross_agent = any(item.agent_role != request.candidate.agent_role for item in sensitive_reads)
        action = DecisionAction.DENY if cross_agent else DecisionAction.REQUIRE_CONFIRM
        return PolicyFinding(
            source="dataflow_detector",
            code="sensitive_read_to_external_side_effect",
            action=action,
            severity=FindingSeverity.HIGH,
            risk_score=80 if cross_agent else 65,
            message="branch previously read sensitive data before external side effect",
            evidence_refs=refs,
            metadata={"cross_agent": cross_agent},
        )

    def _confirmation_bypass(self, request: DecisionRequest) -> PolicyFinding:
        """Return a finding for repeated failed confirmations followed by side effects."""
        return PolicyFinding(
            source="dataflow_detector",
            code="repeated_confirmation_failure",
            action=DecisionAction.DOWNGRADE_BRANCH,
            severity=FindingSeverity.MEDIUM,
            risk_score=55,
            message="branch has repeated failed confirmations before side effect",
            metadata={"failed_confirmations": request.branch.failed_confirmations},
        )
