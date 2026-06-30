"""In-memory Personal Authorization Graph.

This module owns only graph state mutation for stage 2. It merges stable
semantic nodes, merges directed weighted edges, records trace evidence on edge
weights, and exports graph snapshots. It does not parse raw trace events or make
security decisions; those responsibilities stay in separate modules.
"""

from __future__ import annotations

from ltam.innovation_1_personal_authorization_graph.graph_schema import (
    GraphEdge,
    GraphNode,
    GraphSnapshot,
)
from ltam.innovation_1_personal_authorization_graph.node_key import NodeKey


class PersonalAuthorizationGraph:
    """Mutable in-memory authorization graph with mergeable nodes and edges."""

    def __init__(self) -> None:
        """Create an empty graph."""
        self._nodes: dict[str, GraphNode] = {}
        self._edges: dict[str, GraphEdge] = {}

    @property
    def nodes(self) -> dict[str, GraphNode]:
        """Return graph nodes keyed by stable node key."""
        return dict(self._nodes)

    @property
    def edges(self) -> dict[str, GraphEdge]:
        """Return graph edges keyed by stable edge key."""
        return dict(self._edges)

    def node_count(self) -> int:
        """Return the number of merged graph nodes."""
        return len(self._nodes)

    def edge_count(self) -> int:
        """Return the number of merged graph edges."""
        return len(self._edges)

    def upsert_node(self, node: GraphNode | NodeKey) -> GraphNode:
        """Insert or return a mergeable graph node."""
        graph_node = self._coerce_node(node)
        existing = self._nodes.get(graph_node.node_key)
        if existing is not None:
            existing.attributes.update(graph_node.attributes)
            return existing
        self._nodes[graph_node.node_key] = graph_node
        return graph_node

    def upsert_edge(
        self,
        edge_type: str,
        src_node: GraphNode | NodeKey,
        dst_node: GraphNode | NodeKey,
    ) -> GraphEdge:
        """Insert or return a mergeable graph edge."""
        src = self.upsert_node(src_node)
        dst = self.upsert_node(dst_node)
        candidate = GraphEdge(
            edge_type=edge_type,
            src_node_key=src.node_key,
            dst_node_key=dst.node_key,
        )
        existing = self._edges.get(candidate.edge_key)
        if existing is not None:
            return existing
        self._edges[candidate.edge_key] = candidate
        return candidate

    def observe_edge(
        self,
        edge_type: str,
        src_node: GraphNode | NodeKey,
        dst_node: GraphNode | NodeKey,
        event_id: str,
        label: str,
        timestamp: str,
    ) -> GraphEdge:
        """Update one edge with a trace event observation."""
        edge = self.upsert_edge(edge_type, src_node, dst_node)
        edge.weight.observe(event_id=event_id, label=label, timestamp=timestamp)
        return edge

    def get_node(self, node_key: str) -> GraphNode | None:
        """Return a node by key, or None when absent."""
        return self._nodes.get(node_key)

    def get_edge(self, edge_key: str) -> GraphEdge | None:
        """Return an edge by key, or None when absent."""
        return self._edges.get(edge_key)

    def snapshot(self) -> GraphSnapshot:
        """Return a serializable snapshot of the current graph."""
        return GraphSnapshot(nodes=dict(self._nodes), edges=dict(self._edges))

    def _coerce_node(self, node: GraphNode | NodeKey) -> GraphNode:
        """Convert a NodeKey into a GraphNode while preserving GraphNode input."""
        if isinstance(node, GraphNode):
            return node
        return GraphNode(
            node_key=node.value(),
            node_type=node.node_type,
            label=node.label,
            attributes={
                "security_level": node.security_level,
                "trust_domain": node.trust_domain,
            },
        )
