"""Final hybrid enforcement decision engine for innovation 2.

This module combines static hard rules, path policy hits, authorization-profile
drift, branch dataflow risk, and cross-agent privilege laundering signals. It
emits one deterministic decision and can create a signed DecisionReceipt. It
does not execute external tools.
"""

from __future__ import annotations

from datetime import UTC, datetime

from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    AuthorizationPathProfile,
)
from ltam.innovation_1_personal_authorization_graph.path_policy_index import (
    PathPolicyIndex,
)
from ltam.innovation_1_personal_authorization_graph.user_preference_schema import (
    UserPreferenceSnapshot,
)
from ltam.innovation_2_hybrid_enforcement.dataflow_detector import DataflowDetector
from ltam.innovation_2_hybrid_enforcement.drift_detector import DriftDetector
from ltam.innovation_2_hybrid_enforcement.path_policy_checker import PathPolicyChecker
from ltam.innovation_2_hybrid_enforcement.personalized_policy_checker import (
    PersonalizedPolicyChecker,
)
from ltam.innovation_2_hybrid_enforcement.policy_config import StaticPolicyConfig
from ltam.innovation_2_hybrid_enforcement.privilege_laundering_detector import (
    PrivilegeLaunderingDetector,
)
from ltam.innovation_2_hybrid_enforcement.schemas import (
    DecisionAction,
    DecisionReceipt,
    DecisionRequest,
    DecisionResult,
    PolicyFinding,
)
from ltam.innovation_2_hybrid_enforcement.static_policy import StaticPolicyEvaluator
from ltam.shared.runtime.crypto import new_id, sign_payload, stable_hash


class HybridDecisionEngine:
    """Combine innovation-2 policy signals into one final decision."""

    def __init__(
        self,
        config: StaticPolicyConfig | None = None,
        path_index: PathPolicyIndex | None = None,
    ) -> None:
        """Create a decision engine with optional policy config and path index."""
        self.config = config or StaticPolicyConfig()
        self.static_policy = StaticPolicyEvaluator(self.config)
        self.path_checker = PathPolicyChecker(path_index)
        self.personalized_checker = PersonalizedPolicyChecker()
        self.drift_detector = DriftDetector(self.config)
        self.dataflow_detector = DataflowDetector(self.config)
        self.laundering_detector = PrivilegeLaunderingDetector(self.config)

    def decide(
        self,
        request: DecisionRequest,
        profile: AuthorizationPathProfile | None = None,
        user_preferences: UserPreferenceSnapshot | None = None,
    ) -> DecisionResult:
        """Return the final hybrid enforcement decision for a request."""
        findings = self._collect_findings(request, profile, user_preferences)
        action = self._final_action(findings)
        score = self._risk_score(findings)
        branch_downgrade = any(
            finding.action == DecisionAction.DOWNGRADE_BRANCH for finding in findings
        )
        return DecisionResult(
            request_id=request.request_id,
            action=action,
            risk_score=score,
            findings=tuple(findings),
            policy_version=self.config.policy_version,
            branch_downgrade=branch_downgrade,
        )

    def create_receipt(
        self,
        request: DecisionRequest,
        result: DecisionResult,
        timestamp: str | None = None,
    ) -> DecisionReceipt:
        """Create a signed decision receipt binding request and result."""
        ts = timestamp or datetime.now(UTC).isoformat()
        policy_hash = stable_hash(self.config.to_dict())
        request_hash = stable_hash(request.to_dict())
        payload = {
            "request_hash": request_hash,
            "result": result.to_dict(),
            "timestamp": ts,
            "policy_hash": policy_hash,
        }
        return DecisionReceipt(
            receipt_id=new_id("decision_receipt"),
            request_hash=request_hash,
            result=result,
            timestamp=ts,
            policy_hash=policy_hash,
            signature=sign_payload(payload),
        )

    def _collect_findings(
        self,
        request: DecisionRequest,
        profile: AuthorizationPathProfile | None,
        user_preferences: UserPreferenceSnapshot | None,
    ) -> list[PolicyFinding]:
        """Collect findings from all innovation-2 detectors."""
        findings: list[PolicyFinding] = []
        findings.extend(self.static_policy.evaluate(request))
        findings.extend(self.path_checker.check(request.candidate))
        findings.extend(self.personalized_checker.check(profile, user_preferences))
        findings.extend(self.drift_detector.detect(profile))
        findings.extend(self.dataflow_detector.detect(request))
        findings.extend(self.laundering_detector.detect(request))
        return findings

    def _final_action(self, findings: list[PolicyFinding]) -> DecisionAction:
        """Return final action using the documented priority order."""
        if any(finding.action == DecisionAction.DENY for finding in findings):
            return DecisionAction.DENY
        if any(
            finding.action == DecisionAction.DOWNGRADE_BRANCH for finding in findings
        ):
            return DecisionAction.DOWNGRADE_BRANCH
        if any(
            finding.action == DecisionAction.REQUIRE_CONFIRM for finding in findings
        ):
            return DecisionAction.REQUIRE_CONFIRM
        if any(finding.action == DecisionAction.ALLOW for finding in findings):
            return DecisionAction.ALLOW
        return DecisionAction.REQUIRE_CONFIRM

    def _risk_score(self, findings: list[PolicyFinding]) -> int:
        """Return clipped aggregate risk score from policy findings."""
        score = sum(finding.risk_score for finding in findings)
        return max(0, min(100, score))
