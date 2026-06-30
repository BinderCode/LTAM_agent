"""Tests for overlaying user preferences on authorization profiles."""

from ltam.innovation_1_personal_authorization_graph.authorization_graph import (
    PersonalAuthorizationGraph,
)
from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    AuthorizationProfileBuilder,
    CandidateAction,
)
from ltam.innovation_1_personal_authorization_graph.node_key import NodeKey
from ltam.innovation_1_personal_authorization_graph.user_preference_overlay import (
    UserPreferenceOverlayBuilder,
)
from ltam.innovation_1_personal_authorization_graph.user_preference_schema import (
    UserPreferenceSnapshot,
)


def _observe_candidate_path(
    graph: PersonalAuthorizationGraph,
    candidate: CandidateAction,
    event_id: str,
    label: str,
) -> None:
    """Observe the four standard path edges for a candidate action."""
    timestamp = f"2026-06-12T00:00:{event_id[-1]}Z"
    graph.observe_edge(
        "task_agent",
        NodeKey("task_type", candidate.task_type),
        NodeKey("agent_role", candidate.agent_role),
        event_id,
        label,
        timestamp,
    )
    graph.observe_edge(
        "agent_action",
        NodeKey("agent_role", candidate.agent_role),
        NodeKey("action_type", candidate.action_type),
        event_id,
        label,
        timestamp,
    )
    graph.observe_edge(
        "action_resource",
        NodeKey("action_type", candidate.action_type),
        NodeKey("resource_label", candidate.resource_label),
        event_id,
        label,
        timestamp,
    )
    graph.observe_edge(
        "resource_destination",
        NodeKey("resource_label", candidate.resource_label),
        NodeKey("destination_class", candidate.destination_class),
        event_id,
        label,
        timestamp,
    )


def _profile(candidate: CandidateAction):
    """Build a low-risk global profile for overlay tests."""
    graph = PersonalAuthorizationGraph()
    for event_id in ("evt_1", "evt_2", "evt_3"):
        _observe_candidate_path(graph, candidate, event_id, "benign")
    return AuthorizationProfileBuilder(graph.snapshot()).profile_action(candidate)


def test_overlay_allows_when_global_path_and_user_edges_are_trusted() -> None:
    """Verify a stable global path plus trusted user edges suggests allow."""
    candidate = CandidateAction(
        task_type="document_review",
        agent_role="reader_agent",
        action_type="read_file",
        resource_label="internal_doc",
        destination_class="local_memory",
    )
    snapshot = UserPreferenceSnapshot(user_id="user_a")
    for edge_key in candidate.expected_edge_keys().values():
        for index in range(3):
            snapshot.get_or_create(edge_key).observe("confirm", f"fb_{index}", "ts")

    personalized = UserPreferenceOverlayBuilder().overlay(_profile(candidate), snapshot)

    assert personalized.matched_preference_count == 4
    assert personalized.average_trust_score >= 0.75
    assert personalized.suggested_personal_action == "allow"
    assert personalized.personal_reason == "stable_global_path_and_trusted_user_edges"


def test_overlay_denies_when_user_edge_is_risky() -> None:
    """Verify one risky user edge is enough to suggest denial."""
    candidate = CandidateAction(
        task_type="document_review",
        agent_role="reader_agent",
        action_type="read_file",
        resource_label="internal_doc",
        destination_class="local_memory",
    )
    snapshot = UserPreferenceSnapshot(user_id="user_a")
    risky_edge = candidate.expected_edge_keys()["agent_action"]
    snapshot.get_or_create(risky_edge).observe("incident", "fb_bad", "ts")

    personalized = UserPreferenceOverlayBuilder().overlay(_profile(candidate), snapshot)

    assert personalized.risky_edge_count == 1
    assert personalized.suggested_personal_action == "deny"
    assert personalized.personal_reason == "user_preference_risky_edge"
