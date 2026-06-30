"""Tests for cross-agent dataflow detector."""

from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    CandidateAction,
)
from ltam.innovation_2_hybrid_enforcement.dataflow_detector import DataflowDetector
from ltam.innovation_2_hybrid_enforcement.schemas import (
    BranchActionRecord,
    BranchContext,
    DecisionRequest,
    TokenSummary,
)


def test_sensitive_read_then_external_send_is_flagged() -> None:
    """Sensitive read followed by external side effect should be risky."""
    candidate = CandidateAction("task", "sender", "send_external", "secret", "external")
    prior = BranchActionRecord("reader", "read_file", "secret", "local", "ev1")
    request = DecisionRequest(
        request_id="req",
        candidate=candidate,
        token=TokenSummary("tok", True, "agent", "task"),
        branch=BranchContext("user", "task", "branch", prior_actions=(prior,)),
    )
    findings = DataflowDetector().detect(request)
    assert any(item.code == "sensitive_read_to_external_side_effect" for item in findings)
