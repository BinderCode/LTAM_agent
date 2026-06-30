"""Tests for read-only Personal Authorization Graph queries."""

from ltam.innovation_1_personal_authorization_graph.authorization_graph import (
    PersonalAuthorizationGraph,
)
from ltam.innovation_1_personal_authorization_graph.graph_query import (
    AuthorizationGraphQuery,
)
from ltam.innovation_1_personal_authorization_graph.node_key import NodeKey


def _build_query_graph() -> PersonalAuthorizationGraph:
    """Build a graph with normal, violation, and path-risk evidence."""
    graph = PersonalAuthorizationGraph()
    graph.observe_edge(
        "agent_action",
        NodeKey("agent_role", "reader_agent"),
        NodeKey("action_type", "read_file"),
        event_id="evt_normal_1",
        label="benign",
        timestamp="2026-06-11T00:00:00Z",
    )
    graph.observe_edge(
        "agent_action",
        NodeKey("agent_role", "reader_agent"),
        NodeKey("action_type", "read_file"),
        event_id="evt_normal_2",
        label="benign",
        timestamp="2026-06-11T00:01:00Z",
    )
    graph.observe_edge(
        "resource_destination",
        NodeKey("resource_label", "customer_data"),
        NodeKey("destination_class", "external_domain"),
        event_id="evt_violation_1",
        label="violation",
        timestamp="2026-06-11T00:02:00Z",
    )
    graph.observe_edge(
        "path_risk",
        NodeKey("path", "lineage_abc", security_level="high"),
        NodeKey("risk_event", "data_exfiltration", security_level="high"),
        event_id="evt_violation_1",
        label="violation",
        timestamp="2026-06-11T00:02:00Z",
    )
    return graph


def test_top_normal_edges_excludes_violation_edges() -> None:
    """Verify stable normal query returns only non-violation edges."""
    query = AuthorizationGraphQuery(_build_query_graph().snapshot())

    results = query.top_normal_edges()

    assert len(results) == 1
    assert results[0].edge_type == "agent_action"
    assert results[0].normal_count == 2
    assert results[0].violation_count == 0
    assert results[0].evidence_refs == ["evt_normal_1", "evt_normal_2"]


def test_violation_edges_returns_ranked_violation_evidence() -> None:
    """Verify violation query returns edges with violation counts."""
    query = AuthorizationGraphQuery(_build_query_graph().snapshot())

    results = query.violation_edges()

    assert len(results) == 2
    assert all(result.violation_count == 1 for result in results)
    assert {result.edge_type for result in results} == {
        "resource_destination",
        "path_risk",
    }


def test_path_risk_edges_filters_path_risk_only() -> None:
    """Verify path-risk query returns only path_hash to risk_event edges."""
    query = AuthorizationGraphQuery(_build_query_graph().snapshot())

    results = query.path_risk_edges()

    assert len(results) == 1
    assert results[0].edge_type == "path_risk"
    assert results[0].src_label == "lineage_abc"
    assert results[0].dst_label == "data_exfiltration"


def test_edges_for_evidence_finds_all_related_edges() -> None:
    """Verify trace event id can explain all graph edges it updated."""
    query = AuthorizationGraphQuery(_build_query_graph().snapshot())

    results = query.edges_for_evidence("evt_violation_1")

    assert len(results) == 2
    assert {result.edge_type for result in results} == {
        "resource_destination",
        "path_risk",
    }


def test_evidence_refs_for_missing_edge_returns_empty_list() -> None:
    """Verify missing edge evidence lookup is safe."""
    query = AuthorizationGraphQuery(_build_query_graph().snapshot())

    assert query.evidence_refs_for_edge("missing") == []
