"""Tests for cross-agent privilege laundering detection."""

from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    CandidateAction,
)
from ltam.innovation_2_hybrid_enforcement.privilege_laundering_detector import (
    PrivilegeLaunderingDetector,
)
from ltam.innovation_2_hybrid_enforcement.schemas import (
    BranchActionRecord,
    BranchContext,
    DecisionRequest,
    TokenSummary,
)


def test_low_privilege_origin_to_privileged_side_effect_is_flagged() -> None:
    """Low-to-high role chain should be treated as laundering risk."""
    candidate = CandidateAction("task", "admin", "write_file", "secret", "local")
    request = DecisionRequest(
        request_id="req",
        candidate=candidate,
        token=TokenSummary("tok", True, "agent", "task"),
        branch=BranchContext(
            "user",
            "task",
            "branch",
            agent_role_chain=("assistant", "admin"),
            on_behalf_of="assistant",
        ),
    )
    findings = PrivilegeLaunderingDetector().detect(request)
    assert any(item.code == "low_to_high_privilege_side_effect" for item in findings)


def test_cross_agent_partial_permission_composition_is_denied() -> None:
    """Different agents combining sensitive read and external send should be denied."""
    candidate = CandidateAction("task", "sender", "send_external", "secret", "external")
    prior = BranchActionRecord("reader", "read_file", "secret", "local", "ev1")
    request = DecisionRequest(
        request_id="req",
        candidate=candidate,
        token=TokenSummary("tok", True, "agent", "task"),
        branch=BranchContext(
            "user",
            "task",
            "branch",
            agent_role_chain=("reader", "sender"),
            on_behalf_of="reader",
            prior_actions=(prior,),
        ),
    )
    findings = PrivilegeLaunderingDetector().detect(request)
    assert any(item.code == "cross_agent_partial_permission_composition" for item in findings)
