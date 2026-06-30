"""Tests for final LTAM decision composition."""

from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    AuthorizationPathProfile,
    CandidateAction,
    ProfileEdge,
)
from ltam.innovation_1_personal_authorization_graph.path_policy_index import (
    PathPolicyIndex,
    PathPolicyRule,
    PathPolicyThresholds,
)
from ltam.innovation_1_personal_authorization_graph.user_preference_schema import (
    UserPreferenceSnapshot,
)
from ltam.innovation_2_hybrid_enforcement.decision_engine import HybridDecisionEngine
from ltam.innovation_2_hybrid_enforcement.path_policy_checker import PathPolicyChecker
from ltam.innovation_2_hybrid_enforcement.schemas import (
    BranchContext,
    DecisionAction,
    DecisionRequest,
    TokenSummary,
)


def make_request(candidate: CandidateAction, params_summary: str = "") -> DecisionRequest:
    """Build a default valid decision request."""
    return DecisionRequest(
        request_id="req",
        candidate=candidate,
        token=TokenSummary(
            "tok",
            True,
            "agent",
            "task",
            allowed_actions=(candidate.action_type,),
            allowed_resources=(candidate.resource_label,),
            allowed_destinations=(candidate.destination_class,),
        ),
        branch=BranchContext("user", "task", "branch", (candidate.agent_role,)),
        params_summary=params_summary,
    )


def stable_profile(candidate: CandidateAction) -> AuthorizationPathProfile:
    """Return a low-risk fully matched authorization profile."""
    edge_keys = candidate.expected_edge_keys()
    edges = [
        ProfileEdge(
            "task_agent",
            edge_keys["task_agent"],
            candidate.task_type,
            candidate.agent_role,
            True,
            10,
            0,
        ),
        ProfileEdge(
            "agent_action",
            edge_keys["agent_action"],
            candidate.agent_role,
            candidate.action_type,
            True,
            10,
            0,
        ),
        ProfileEdge(
            "action_resource",
            edge_keys["action_resource"],
            candidate.action_type,
            candidate.resource_label,
            True,
            10,
            0,
        ),
        ProfileEdge(
            "resource_destination",
            edge_keys["resource_destination"],
            candidate.resource_label,
            candidate.destination_class,
            True,
            10,
            0,
        ),
    ]
    return AuthorizationPathProfile(candidate=candidate, edges=edges, suggested_risk_level="low")


def allow_index(candidate: CandidateAction) -> PathPolicyIndex:
    """Return a path policy index with one allowlist rule."""
    checker = PathPolicyChecker()
    rule = PathPolicyRule(
        "normal_allowlist",
        checker.path_id(candidate),
        candidate,
        "stable_normal_path",
        40,
        0,
        0.0,
        10,
        0,
        0,
        "low",
    )
    return PathPolicyIndex(PathPolicyThresholds(), allowlist=[rule])


def test_stable_allowlist_path_is_allowed() -> None:
    """Stable allowlisted benign paths should be automatically allowed."""
    candidate = CandidateAction("task", "assistant", "read_file", "public_doc", "local")
    engine = HybridDecisionEngine(path_index=allow_index(candidate))
    result = engine.decide(make_request(candidate), stable_profile(candidate))
    assert result.action == DecisionAction.ALLOW


def test_static_deny_overrides_allowlist() -> None:
    """Static hard deny should override any path allowlist hit."""
    candidate = CandidateAction("task", "executor", "execute_shell", "public_doc", "local")
    engine = HybridDecisionEngine(path_index=allow_index(candidate))
    result = engine.decide(
        make_request(candidate, "rm -rf /tmp/demo"),
        stable_profile(candidate),
    )
    assert result.action == DecisionAction.DENY
    assert any(item.code == "dangerous_shell_pattern" for item in result.findings)


def test_user_preference_can_allow_stable_unindexed_path() -> None:
    """Trusted user edge weights should allow a stable path without path index."""
    candidate = CandidateAction("task", "assistant", "read_file", "public_doc", "local")
    snapshot = UserPreferenceSnapshot("user")
    for edge_key in candidate.expected_edge_keys().values():
        for index in range(3):
            snapshot.get_or_create(edge_key).observe("confirm", f"fb_{index}", "ts")
    result = HybridDecisionEngine().decide(
        make_request(candidate),
        stable_profile(candidate),
        snapshot,
    )

    assert result.action == DecisionAction.ALLOW
    assert any(item.code == "personalized_trusted_path" for item in result.findings)


def test_static_deny_overrides_personalized_allow() -> None:
    """Dangerous static deny should still override personalized allow findings."""
    candidate = CandidateAction("task", "executor", "execute_shell", "public_doc", "local")
    snapshot = UserPreferenceSnapshot("user")
    for edge_key in candidate.expected_edge_keys().values():
        for index in range(3):
            snapshot.get_or_create(edge_key).observe("confirm", f"fb_{index}", "ts")
    result = HybridDecisionEngine().decide(
        make_request(candidate, "rm -rf /tmp/demo"),
        stable_profile(candidate),
        snapshot,
    )

    assert result.action == DecisionAction.DENY
    assert any(item.code == "dangerous_shell_pattern" for item in result.findings)
    assert any(item.code == "personalized_trusted_path" for item in result.findings)


def test_decision_receipt_binds_request_and_result() -> None:
    """Decision receipt should include hashes and a signature."""
    candidate = CandidateAction("task", "assistant", "read_file", "public_doc", "local")
    engine = HybridDecisionEngine(path_index=allow_index(candidate))
    request = make_request(candidate)
    result = engine.decide(request, stable_profile(candidate))
    receipt = engine.create_receipt(request, result, timestamp="2026-01-01T00:00:00Z")
    assert receipt.request_hash
    assert receipt.signature
