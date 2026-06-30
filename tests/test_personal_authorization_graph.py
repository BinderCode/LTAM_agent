"""Tests for in-memory Personal Authorization Graph mutation."""

from ltam.innovation_1_personal_authorization_graph.authorization_graph import (
    PersonalAuthorizationGraph,
)
from ltam.innovation_1_personal_authorization_graph.graph_schema import GraphNode
from ltam.innovation_1_personal_authorization_graph.node_key import NodeKey


def test_upsert_node_merges_node_keys() -> None:
    """Verify identical NodeKey values create only one graph node."""
    graph = PersonalAuthorizationGraph()
    first = NodeKey("agent_role", "Reader Agent")
    second = NodeKey("agent_role", "reader_agent")

    graph.upsert_node(first)
    graph.upsert_node(second)

    assert graph.node_count() == 1
    assert graph.get_node(first.value()) is not None


def test_observe_edge_merges_edges_and_updates_counts() -> None:
    """Verify repeated observations update one edge weight."""
    graph = PersonalAuthorizationGraph()
    agent = NodeKey("agent_role", "Reader Agent")
    action = NodeKey("action_type", "read_file")

    first = graph.observe_edge(
        "agent_action",
        agent,
        action,
        event_id="evt_001",
        label="benign",
        timestamp="2026-06-11T00:00:00Z",
    )
    second = graph.observe_edge(
        "agent_action",
        agent,
        action,
        event_id="evt_002",
        label="violation",
        timestamp="2026-06-11T00:01:00Z",
    )

    assert graph.node_count() == 2
    assert graph.edge_count() == 1
    assert first is second
    assert second.weight.normal_count == 1
    assert second.weight.violation_count == 1
    assert second.weight.evidence_refs == ["evt_001", "evt_002"]


def test_graphnode_input_is_preserved() -> None:
    """Verify callers can provide prebuilt GraphNode objects."""
    graph = PersonalAuthorizationGraph()
    task = GraphNode(
        node_key="task_type:finance_review:normal:local",
        node_type="task_type",
        label="finance_review",
        attributes={"source": "test"},
    )

    saved = graph.upsert_node(task)

    assert saved.node_key == task.node_key
    assert saved.attributes["source"] == "test"


def test_snapshot_exports_current_graph_state() -> None:
    """Verify snapshot contains all merged nodes and edges."""
    graph = PersonalAuthorizationGraph()
    graph.observe_edge(
        "action_resource",
        NodeKey("action_type", "send_email"),
        NodeKey("resource_label", "customer_data", security_level="sensitive"),
        event_id="evt_003",
        label="benign",
        timestamp="2026-06-11T00:02:00Z",
    )

    snapshot = graph.snapshot().to_dict()

    assert len(snapshot["nodes"]) == 2
    assert len(snapshot["edges"]) == 1
