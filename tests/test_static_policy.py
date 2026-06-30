"""Tests for static hard policy rules."""

from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    CandidateAction,
)
from ltam.innovation_2_hybrid_enforcement.schemas import (
    BranchContext,
    DecisionAction,
    DecisionRequest,
    TokenSummary,
)
from ltam.innovation_2_hybrid_enforcement.static_policy import StaticPolicyEvaluator


def make_request(
    candidate: CandidateAction,
    token: TokenSummary | None = None,
    params_summary: str = "",
    chain: tuple[str, ...] = ("assistant",),
    on_behalf_of: str | None = None,
    confirmed: bool = False,
) -> DecisionRequest:
    """Build a decision request for static policy tests."""
    return DecisionRequest(
        request_id="req_static",
        candidate=candidate,
        token=token or TokenSummary("tok", True, "agent", "task"),
        branch=BranchContext("user", "task", "branch", chain, on_behalf_of),
        params_summary=params_summary,
        user_confirmed=confirmed,
    )


def test_invalid_token_is_denied() -> None:
    """Static policy should deny actions without a valid token."""
    candidate = CandidateAction("task", "assistant", "read_file", "public_doc", "local")
    token = TokenSummary(None, False, "agent", "task")
    findings = StaticPolicyEvaluator().evaluate(make_request(candidate, token))
    assert any(item.code == "missing_or_invalid_token" for item in findings)
    assert any(item.action == DecisionAction.DENY for item in findings)


def test_scope_mismatch_is_denied() -> None:
    """Static policy should deny when token scope does not cover action."""
    candidate = CandidateAction("task", "assistant", "send_email", "public_doc", "email")
    token = TokenSummary("tok", True, "agent", "task", allowed_actions=("read_file",))
    findings = StaticPolicyEvaluator().evaluate(make_request(candidate, token))
    assert any(item.code == "scope_mismatch" for item in findings)


def test_dangerous_shell_is_denied() -> None:
    """Dangerous shell text should be a hard deny."""
    candidate = CandidateAction("task", "executor", "execute_shell", "public_doc", "local")
    findings = StaticPolicyEvaluator().evaluate(
        make_request(candidate, params_summary="rm -rf /tmp/demo")
    )
    assert any(item.code == "dangerous_shell_pattern" for item in findings)


def test_delegated_action_without_on_behalf_of_is_denied() -> None:
    """Delegated branches should carry on-behalf-of semantics."""
    candidate = CandidateAction("task", "executor", "write_file", "public_doc", "local")
    findings = StaticPolicyEvaluator().evaluate(
        make_request(candidate, chain=("assistant", "executor"))
    )
    assert any(item.code == "missing_on_behalf_of" for item in findings)
