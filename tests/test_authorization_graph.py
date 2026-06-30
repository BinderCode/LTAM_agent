"""Tests for Personal Authorization Graph schemas."""

import pytest

from ltam.innovation_1_personal_authorization_graph.graph_schema import (
    EdgeWeight,
    GraphEdge,
    GraphNode,
    GraphSnapshot,
)


def test_edge_weight_tracks_minimal_counts_and_evidence() -> None:
    """Verify minimal edge weights update normal and violation counts."""
    weight = EdgeWeight()

    weight.observe("evt_001", label="benign", timestamp="2026-06-11T00:00:00Z")
    weight.observe("evt_002", label="violation", timestamp="2026-06-11T00:01:00Z")
    weight.observe("evt_002", label="violation", timestamp="2026-06-11T00:02:00Z")

    assert weight.normal_count == 1
    assert weight.violation_count == 2
    assert weight.last_seen_ts == "2026-06-11T00:02:00Z"
    assert weight.evidence_refs == ["evt_001", "evt_002"]


def test_graph_edge_key_is_mergeable() -> None:
    """Verify edge_key depends only on type, source, and destination."""
    first = GraphEdge(
        edge_type="agent_action",
        src_node_key="agent_role:travel-agent:normal:local",
        dst_node_key="action_type:http_get:normal:local",
    )
    second = GraphEdge(
        edge_type="agent_action",
        src_node_key="agent_role:travel-agent:normal:local",
        dst_node_key="action_type:http_get:normal:local",
    )

    assert first.edge_key == second.edge_key


def test_graph_snapshot_serializes_nodes_and_edges() -> None:
    """Verify graph snapshot produces JSON-compatible dictionaries."""
    node = GraphNode(
        node_key="action_type:http_get:normal:local",
        node_type="action_type",
        label="http_get",
    )
    edge = GraphEdge(
        edge_type="action_resource",
        src_node_key=node.node_key,
        dst_node_key="resource_label:internal_metadata:normal:local",
    )
    snapshot = GraphSnapshot(nodes={node.node_key: node}, edges={edge.edge_key: edge})

    data = snapshot.to_dict()

    assert data["nodes"][node.node_key]["label"] == "http_get"
    assert data["edges"][edge.edge_key]["edge_type"] == "action_resource"


def test_unknown_edge_type_is_rejected() -> None:
    """Verify graph schema rejects unsupported edge types."""
    with pytest.raises(ValueError):
        GraphEdge(
            edge_type="unsupported",
            src_node_key="a",
            dst_node_key="b",
        )
