"""Graph export structures for visualization.

This module converts Personal Authorization Graph snapshots into a generic
display model containing nodes, edges, labels, weights, and style hints. It does
not depend on benchmark adapters and never mutates the authorization graph.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ltam.innovation_1_personal_authorization_graph.graph_query import (
    AuthorizationGraphQuery,
)
from ltam.innovation_1_personal_authorization_graph.graph_schema import (
    GraphEdge,
    GraphNode,
    GraphSnapshot,
)
from ltam.visualization.style import edge_color, edge_width, node_color


@dataclass(frozen=True)
class DisplayNode:
    """Visualization-ready graph node."""

    node_key: str
    node_type: str
    label: str
    color: str


@dataclass(frozen=True)
class DisplayEdge:
    """Visualization-ready graph edge with compact evidence statistics."""

    edge_key: str
    edge_type: str
    src_node_key: str
    dst_node_key: str
    label: str
    color: str
    width: float
    normal_count: int
    violation_count: int
    evidence_count: int


@dataclass(frozen=True)
class DisplayGraph:
    """Visualization-ready graph with selected nodes and edges."""

    nodes: dict[str, DisplayNode] = field(default_factory=dict)
    edges: list[DisplayEdge] = field(default_factory=list)
    omitted_edge_count: int = 0


class GraphExporter:
    """Export graph snapshots into a bounded display graph."""

    def __init__(self, snapshot: GraphSnapshot) -> None:
        """Create an exporter for one graph snapshot."""
        self.snapshot = snapshot

    def export(
        self,
        max_edges: int = 200,
        mode: str = "mixed",
        edge_type: str | None = None,
    ) -> DisplayGraph:
        """Return a display graph filtered and bounded for visualization."""
        selected = self._select_edges(max_edges=max_edges, mode=mode, edge_type=edge_type)
        nodes = self._collect_nodes(selected)
        display_edges = [self._edge_to_display(edge) for edge in selected]
        return DisplayGraph(
            nodes=nodes,
            edges=display_edges,
            omitted_edge_count=max(len(self.snapshot.edges) - len(selected), 0),
        )

    def _select_edges(
        self,
        max_edges: int,
        mode: str,
        edge_type: str | None,
    ) -> list[GraphEdge]:
        """Select edges for display based on query mode and optional type."""
        query = AuthorizationGraphQuery(self.snapshot)
        if mode == "violation":
            keys = [item.edge_key for item in query.violation_edges(limit=max_edges, edge_type=edge_type)]
        elif mode == "normal":
            keys = [item.edge_key for item in query.top_normal_edges(limit=max_edges, edge_type=edge_type)]
        elif mode == "path_risk":
            keys = [item.edge_key for item in query.path_risk_edges(limit=max_edges)]
        else:
            keys = self._mixed_edge_keys(query, max_edges=max_edges, edge_type=edge_type)
        return [self.snapshot.edges[key] for key in keys if key in self.snapshot.edges]

    def _mixed_edge_keys(
        self,
        query: AuthorizationGraphQuery,
        max_edges: int,
        edge_type: str | None,
    ) -> list[str]:
        """Select a mix of risky and stable edges for overview visualization."""
        risk_limit = max_edges // 2
        normal_limit = max_edges - risk_limit
        risk = query.violation_edges(limit=risk_limit, edge_type=edge_type)
        normal = query.top_normal_edges(limit=normal_limit, edge_type=edge_type)
        seen: set[str] = set()
        keys: list[str] = []
        for item in [*risk, *normal]:
            if item.edge_key not in seen:
                seen.add(item.edge_key)
                keys.append(item.edge_key)
        return keys

    def _collect_nodes(self, edges: list[GraphEdge]) -> dict[str, DisplayNode]:
        """Collect nodes referenced by selected edges."""
        nodes: dict[str, DisplayNode] = {}
        for edge in edges:
            for key in (edge.src_node_key, edge.dst_node_key):
                graph_node = self.snapshot.nodes.get(key) or GraphNode(
                    node_key=key,
                    node_type="unknown",
                    label="unknown",
                )
                nodes[key] = self._node_to_display(graph_node)
        return nodes

    def _node_to_display(self, node: GraphNode) -> DisplayNode:
        """Convert a graph node into a display node."""
        return DisplayNode(
            node_key=node.node_key,
            node_type=node.node_type,
            label=node.label,
            color=node_color(node.node_type),
        )

    def _edge_to_display(self, edge: GraphEdge) -> DisplayEdge:
        """Convert a graph edge into a display edge."""
        normal = edge.weight.normal_count
        violation = edge.weight.violation_count
        return DisplayEdge(
            edge_key=edge.edge_key,
            edge_type=edge.edge_type,
            src_node_key=edge.src_node_key,
            dst_node_key=edge.dst_node_key,
            label=f"{edge.edge_type}\\nN={normal} V={violation}",
            color=edge_color(edge.edge_type, violation),
            width=edge_width(normal, violation),
            normal_count=normal,
            violation_count=violation,
            evidence_count=len(edge.weight.evidence_refs),
        )
