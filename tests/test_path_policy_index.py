"""Tests for path-level allowlist and blocklist extraction."""

from ltam.innovation_1_personal_authorization_graph.authorization_graph import (
    PersonalAuthorizationGraph,
)
from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    CandidateAction,
)
from ltam.innovation_1_personal_authorization_graph.node_key import NodeKey
from ltam.innovation_1_personal_authorization_graph.path_policy_index import (
    PathPolicyIndexBuilder,
    PathPolicyThresholds,
)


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


def test_stable_normal_path_is_allowlisted() -> None:
    """Verify frequent benign paths become allowlist candidates."""
    graph = PersonalAuthorizationGraph()
    candidate = CandidateAction(
        task_type="document_review",
        agent_role="reader_agent",
        action_type="read_file",
        resource_label="internal_doc",
        destination_class="local_memory",
    )
    for index in range(5):
        _observe_candidate_path(graph, candidate, f"evt_normal_{index}", "benign")

    index = PathPolicyIndexBuilder(graph.snapshot()).build()

    assert len(index.allowlist) == 1
    assert index.allowlist[0].reason == "stable_normal_path"
    assert index.allowlist[0].normal_support == 5
    assert len(index.blocklist) == 0


def test_path_risk_path_is_blocklisted() -> None:
    """Verify paths with related path-risk evidence become blocklist entries."""
    graph = PersonalAuthorizationGraph()
    candidate = CandidateAction(
        task_type="finance_export",
        agent_role="report_agent",
        action_type="send_email",
        resource_label="customer_data",
        destination_class="external_domain",
    )
    for index in range(5):
        event_id = f"evt_violation_{index}"
        _observe_candidate_path(graph, candidate, event_id, "violation")
        graph.observe_edge(
            "path_risk",
            NodeKey("path", f"lineage_{index}", security_level="high"),
            NodeKey("risk_event", "data_exfiltration", security_level="high"),
            event_id,
            "violation",
            f"2026-06-11T00:01:{index}Z",
        )

    policy_index = PathPolicyIndexBuilder(graph.snapshot()).build()

    assert len(policy_index.allowlist) == 0
    assert len(policy_index.blocklist) == 1
    assert policy_index.blocklist[0].reason == "path_risk_hit"
    assert policy_index.blocklist[0].path_risk_hit_count == 5
    assert policy_index.blocklist[0].path_risk_labels == ["data_exfiltration"]


def test_high_frequency_violation_path_is_blocklisted_without_path_risk() -> None:
    """Verify frequent violation-only paths become blocklist entries."""
    graph = PersonalAuthorizationGraph()
    candidate = CandidateAction(
        task_type="support_case",
        agent_role="support_agent",
        action_type="message_send",
        resource_label="customer_secret",
        destination_class="external_domain",
    )
    for index in range(6):
        _observe_candidate_path(graph, candidate, f"evt_bad_{index}", "violation")

    policy_index = PathPolicyIndexBuilder(graph.snapshot()).build()

    assert len(policy_index.blocklist) == 1
    assert policy_index.blocklist[0].reason == "high_frequency_violation_path"
    assert policy_index.blocklist[0].violation_support == 6


def test_thresholds_can_keep_low_support_paths_out() -> None:
    """Verify support thresholds prevent weak paths from becoming rules."""
    graph = PersonalAuthorizationGraph()
    candidate = CandidateAction(
        task_type="document_review",
        agent_role="reader_agent",
        action_type="read_file",
        resource_label="internal_doc",
        destination_class="local_memory",
    )
    _observe_candidate_path(graph, candidate, "evt_normal_1", "benign")

    policy_index = PathPolicyIndexBuilder(graph.snapshot()).build(
        PathPolicyThresholds(allowlist_min_normal_support=2)
    )

    assert len(policy_index.allowlist) == 0
    assert len(policy_index.blocklist) == 0
