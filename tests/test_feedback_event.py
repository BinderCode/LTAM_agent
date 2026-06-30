"""Tests for innovation-2 feedback event conversion."""

from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    CandidateAction,
)
from ltam.innovation_2_hybrid_enforcement.feedback_event import decision_to_feedback_event
from ltam.innovation_2_hybrid_enforcement.schemas import (
    BranchContext,
    DecisionAction,
    DecisionRequest,
    DecisionResult,
    TokenSummary,
)


def test_denied_decision_converts_to_violation_feedback_trace() -> None:
    """Denied decisions should produce violation feedback trace events."""
    candidate = CandidateAction("task", "assistant", "send_external", "secret", "external")
    request = DecisionRequest(
        "req",
        candidate,
        TokenSummary("tok", True, "agent", "task"),
        BranchContext("user", "task", "branch"),
    )
    result = DecisionResult("req", DecisionAction.DENY, 90)
    event = decision_to_feedback_event(request, result, "blocked", "2026-01-01T00:00:00Z")
    assert event.event_type == "feedback"
    assert event.label == "violation"
    assert event.decision == "DENY"
