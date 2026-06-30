"""Feedback event conversion for innovation 2.

This module converts decisions and user/system feedback into TrustedTraceEvent
records that innovation 1 can later project back into the Personal
Authorization Graph. It does not update graph state directly.
"""

from __future__ import annotations

from datetime import UTC, datetime

from ltam.innovation_1_personal_authorization_graph.trusted_trace_schema import (
    TrustedTraceEvent,
)
from ltam.innovation_2_hybrid_enforcement.schemas import (
    DecisionAction,
    DecisionRequest,
    DecisionResult,
)
from ltam.shared.runtime.crypto import new_id


def decision_to_feedback_event(
    request: DecisionRequest,
    result: DecisionResult,
    feedback: str,
    timestamp: str | None = None,
) -> TrustedTraceEvent:
    """Convert a decision and feedback label into a trusted trace event."""
    label = _feedback_label(result, feedback)
    ts = timestamp or datetime.now(UTC).isoformat()
    return TrustedTraceEvent(
        event_id=new_id("feedback"),
        user_id=request.branch.user_id,
        task_id=request.branch.task_id,
        task_type=request.candidate.task_type,
        agent_id=request.token.agent_id,
        agent_role=request.candidate.agent_role,
        event_type="feedback",
        timestamp=ts,
        label=label,
        parent_token_id=request.token.token_id,
        token_id=request.token.token_id,
        branch_id=request.branch.branch_id,
        action_type=request.candidate.action_type,
        resource_label=request.candidate.resource_label,
        destination_class=request.candidate.destination_class,
        params_hash=request.params_hash,
        decision=result.action.value,
        lineage_hash=request.token.lineage_hash,
        policy_hash=result.policy_version,
        metadata={
            "request_id": request.request_id,
            "feedback": feedback,
            "risk_score": result.risk_score,
            "decision_evidence_refs": list(result.evidence_refs),
        },
    )


def _feedback_label(result: DecisionResult, feedback: str) -> str:
    """Return the trusted trace label corresponding to feedback and decision."""
    normalized = feedback.strip().lower()
    if normalized in {"reject", "rejected", "deny", "denied", "blocked"}:
        return "violation"
    if result.action in {DecisionAction.DENY, DecisionAction.DOWNGRADE_BRANCH}:
        return "violation"
    if normalized in {"confirm", "confirmed", "allow", "allowed"}:
        return "benign"
    return "risky"
