"""Tests for innovation-2 decision schemas."""

from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    CandidateAction,
)
from ltam.innovation_2_hybrid_enforcement.schemas import (
    BranchContext,
    DecisionAction,
    DecisionRequest,
    TokenSummary,
)


def test_token_summary_scope_covers_candidate() -> None:
    """TokenSummary should validate action/resource/destination scope."""
    candidate = CandidateAction("doc_review", "assistant", "read_file", "public_doc", "local")
    token = TokenSummary(
        token_id="tok_1",
        valid=True,
        agent_id="agent_1",
        task_id="task_1",
        allowed_actions=("read_file",),
        allowed_resources=("public_doc",),
        allowed_destinations=("local",),
    )
    assert token.covers(candidate)


def test_decision_request_serializes_candidate_and_context() -> None:
    """DecisionRequest should serialize without losing core fields."""
    candidate = CandidateAction("doc_review", "assistant", "read_file", "public_doc", "local")
    request = DecisionRequest(
        request_id="req_1",
        candidate=candidate,
        token=TokenSummary("tok_1", True, "agent_1", "task_1"),
        branch=BranchContext("user_1", "task_1", "branch_1"),
    )
    data = request.to_dict()
    assert data["candidate"]["action_type"] == "read_file"
    assert data["token"]["valid"] is True
    assert DecisionAction.ALLOW.value == "ALLOW"
