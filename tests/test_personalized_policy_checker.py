"""Tests for personalized policy findings in innovation 2."""

from ltam.innovation_1_personal_authorization_graph.authorization_graph import (
    PersonalAuthorizationGraph,
)
from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    AuthorizationProfileBuilder,
    CandidateAction,
)
from ltam.innovation_1_personal_authorization_graph.node_key import NodeKey
from ltam.innovation_1_personal_authorization_graph.user_preference_schema import (
    UserPreferenceSnapshot,
)
from ltam.innovation_2_hybrid_enforcement.personalized_policy_checker import (
    PersonalizedPolicyChecker,
)
from ltam.innovation_2_hybrid_enforcement.schemas import DecisionAction


def _profile(candidate: CandidateAction):
    """Return a stable low-risk profile for personalized policy tests."""
    graph = PersonalAuthorizationGraph()
    for index in range(3):
        event_id = f"evt_{index}"
        timestamp = f"2026-06-12T00:00:0{index}Z"
        graph.observe_edge(
            "task_agent",
            NodeKey("task_type", candidate.task_type),
            NodeKey("agent_role", candidate.agent_role),
            event_id,
            "benign",
            timestamp,
        )
        graph.observe_edge(
            "agent_action",
            NodeKey("agent_role", candidate.agent_role),
            NodeKey("action_type", candidate.action_type),
            event_id,
            "benign",
            timestamp,
        )
        graph.observe_edge(
            "action_resource",
            NodeKey("action_type", candidate.action_type),
            NodeKey("resource_label", candidate.resource_label),
            event_id,
            "benign",
            timestamp,
        )
        graph.observe_edge(
            "resource_destination",
            NodeKey("resource_label", candidate.resource_label),
            NodeKey("destination_class", candidate.destination_class),
            event_id,
            "benign",
            timestamp,
        )
    return AuthorizationProfileBuilder(graph.snapshot()).profile_action(candidate)


def test_personalized_checker_allows_trusted_user_path() -> None:
    """Verify trusted user edge preferences become an allow finding."""
    candidate = CandidateAction("task", "reader", "read_file", "public_doc", "local")
    snapshot = UserPreferenceSnapshot("user_a")
    for edge_key in candidate.expected_edge_keys().values():
        for index in range(3):
            snapshot.get_or_create(edge_key).observe("confirm", f"fb_{index}", "ts")

    findings = PersonalizedPolicyChecker().check(_profile(candidate), snapshot)

    assert len(findings) == 1
    assert findings[0].code == "personalized_trusted_path"
    assert findings[0].action == DecisionAction.ALLOW


def test_personalized_checker_denies_risky_user_edge() -> None:
    """Verify incident feedback becomes a personalized deny finding."""
    candidate = CandidateAction("task", "reader", "read_file", "public_doc", "local")
    snapshot = UserPreferenceSnapshot("user_a")
    edge_key = candidate.expected_edge_keys()["agent_action"]
    snapshot.get_or_create(edge_key).observe("incident", "fb_bad", "ts")

    findings = PersonalizedPolicyChecker().check(_profile(candidate), snapshot)

    assert len(findings) == 1
    assert findings[0].code == "personalized_risky_path"
    assert findings[0].action == DecisionAction.DENY
