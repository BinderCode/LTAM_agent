"""Tests for LTAM authorization graph visualization."""

from ltam.innovation_1_personal_authorization_graph.authorization_graph import (
    PersonalAuthorizationGraph,
)
from ltam.innovation_1_personal_authorization_graph.node_key import NodeKey
from ltam.visualization.graph_export import GraphExporter
from ltam.visualization.graphviz_renderer import GraphvizRenderer
from ltam.visualization.html_renderer import HtmlGraphRenderer
from ltam.visualization.cytoscape_renderer import CytoscapeGraphRenderer


def _graph() -> PersonalAuthorizationGraph:
    """Build a small graph with normal and violation edges."""
    graph = PersonalAuthorizationGraph()
    graph.observe_edge(
        "agent_action",
        NodeKey("agent_role", "reader_agent"),
        NodeKey("action_type", "read_file"),
        "evt_normal",
        "benign",
        "2026-06-11T00:00:00Z",
    )
    graph.observe_edge(
        "path_risk",
        NodeKey("path", "lineage_abc", security_level="high"),
        NodeKey("risk_event", "data_exfiltration", security_level="high"),
        "evt_violation",
        "violation",
        "2026-06-11T00:01:00Z",
    )
    return graph


def test_graph_export_violation_mode_selects_risk_edges() -> None:
    """Verify violation mode exports risky edges and referenced nodes."""
    display = GraphExporter(_graph().snapshot()).export(mode="violation", max_edges=10)

    assert len(display.edges) == 1
    assert display.edges[0].edge_type == "path_risk"
    assert len(display.nodes) == 2


def test_graphviz_renderer_outputs_dot_and_fallback_svg() -> None:
    """Verify DOT and fallback SVG contain graph content."""
    display = GraphExporter(_graph().snapshot()).export(mode="mixed", max_edges=10)
    renderer = GraphvizRenderer()

    dot = renderer.to_dot(display)
    svg = renderer._fallback_svg(display)

    assert "digraph LTAMAuthorizationGraph" in dot
    assert "reader_agent" in dot
    assert "<svg" in svg
    assert "LTAM Authorization Graph" in svg


def test_html_renderer_outputs_edge_table() -> None:
    """Verify HTML output contains interactive graph and edge table."""
    display = GraphExporter(_graph().snapshot()).export(mode="mixed", max_edges=10)
    html = HtmlGraphRenderer().to_html(display)

    assert "graph-svg" in html
    assert "Relation Flow Panels" in html
    assert "flow-row" in html
    assert "data-filter=\"risk\"" in html
    assert "Click a node or edge" in html
    assert "<table>" in html
    assert "path_risk" in html
    assert "omitted edges" in html


def test_cytoscape_renderer_outputs_interactive_graph() -> None:
    """Verify Cytoscape HTML contains graph elements and controls."""
    display = GraphExporter(_graph().snapshot()).export(mode="mixed", max_edges=10)
    html = CytoscapeGraphRenderer().to_html(display)

    assert "cytoscape.min.js" in html
    assert "LTAM_ELEMENTS" in html
    assert "layoutSelect" in html
    assert "edgeTypeSelect" in html
    assert "riskSelect" in html
    assert "risk-edge" in html
    assert "path_risk" in html
