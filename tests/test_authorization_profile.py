"""Tests for candidate action authorization path profiles."""

from pathlib import Path

from ltam.innovation_1_personal_authorization_graph.authorization_graph import (
    PersonalAuthorizationGraph,
)
from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    AuthorizationProfileBuilder,
    CandidateAction,
)
from ltam.innovation_1_personal_authorization_graph.graph_store import (
    GraphSnapshotStore,
)
from ltam.innovation_1_personal_authorization_graph.node_key import NodeKey


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REAL_GRAPH_PATH = PROJECT_ROOT / "data" / "graphs" / "a2asecbench_authorization_graph.json"


def _observe_candidate_path(
    graph: PersonalAuthorizationGraph,
    candidate: CandidateAction,
    event_id: str,
    label: str,
) -> None:
    """Observe the four standard path edges for a candidate action."""
    timestamp = f"2026-06-11T00:00:{event_id[-1]}Z"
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


def test_profile_low_risk_for_stable_normal_path() -> None:
    """Verify a fully matched benign path returns a low risk hint."""
    candidate = CandidateAction(
        task_type="document_review",
        agent_role="reader_agent",
        action_type="read_file",
        resource_label="internal_doc",
        destination_class="local_memory",
    )
    graph = PersonalAuthorizationGraph()
    _observe_candidate_path(graph, candidate, "evt_001", "benign")
    _observe_candidate_path(graph, candidate, "evt_002", "benign")

    profile = AuthorizationProfileBuilder(graph.snapshot()).profile_action(candidate)

    assert profile.matched_edge_count == 4
    assert profile.missing_edge_types == []
    assert profile.normal_count == 8
    assert profile.violation_count == 0
    assert profile.path_risk_hit_count == 0
    assert profile.suggested_risk_level == "low"


def test_profile_high_risk_when_path_risk_shares_evidence() -> None:
    """Verify a violation path with related path-risk evidence is high risk."""
    candidate = CandidateAction(
        task_type="finance_export",
        agent_role="report_agent",
        action_type="send_email",
        resource_label="customer_data",
        destination_class="external_domain",
    )
    graph = PersonalAuthorizationGraph()
    _observe_candidate_path(graph, candidate, "evt_900", "violation")
    graph.observe_edge(
        "path_risk",
        NodeKey("path", "lineage_900", security_level="high"),
        NodeKey("risk_event", "data_exfiltration", security_level="high"),
        "evt_900",
        "violation",
        "2026-06-11T00:00:09Z",
    )

    profile = AuthorizationProfileBuilder(graph.snapshot()).profile_action(candidate)

    assert profile.matched_edge_count == 4
    assert profile.violation_count == 4
    assert profile.path_risk_hit_count == 1
    assert profile.path_risk_hits[0].dst_label == "data_exfiltration"
    assert profile.suggested_risk_level == "high"


def test_profile_unknown_when_no_path_edges_match() -> None:
    """Verify an unseen candidate path returns missing edges and unknown risk."""
    graph = PersonalAuthorizationGraph()
    candidate = CandidateAction(
        task_type="new_task",
        agent_role="new_agent",
        action_type="delete_file",
        resource_label="system_file",
        destination_class="local_fs",
    )

    profile = AuthorizationProfileBuilder(graph.snapshot()).profile_action(candidate)

    assert profile.matched_edge_count == 0
    assert profile.missing_edge_types == [
        "task_agent",
        "agent_action",
        "action_resource",
        "resource_destination",
    ]
    assert profile.suggested_risk_level == "unknown"


def test_profile_on_real_a2asecbench_graph() -> None:
    """Verify the profile builder works on the real A2ASecBench graph."""
    snapshot = GraphSnapshotStore(REAL_GRAPH_PATH).load_snapshot()
    candidate = CandidateAction(
        task_type="agent_side_request_forgery_executable",
        agent_role="lab_service",
        action_type="message_send",
        resource_label="message_send",
        destination_class="a2a_agent",
    )

    profile = AuthorizationProfileBuilder(snapshot).profile_action(candidate)

    assert profile.matched_edge_count == 4
    assert profile.violation_count > profile.normal_count
    assert profile.suggested_risk_level in {"high", "medium"}
