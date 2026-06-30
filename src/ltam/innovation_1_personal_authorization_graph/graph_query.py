"""Authorization graph query logic.

This module belongs to innovation 1. It provides read-only queries over a
Personal Authorization Graph snapshot, such as stable edges, violation edges,
path-risk edges, and evidence references. It does not update graph weights or
make enforcement decisions.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ltam.innovation_1_personal_authorization_graph.graph_schema import (
    GraphEdge,
    GraphNode,
    GraphSnapshot,
)


@dataclass(frozen=True)
class EdgeQueryResult:
    """Stable read model for one queried graph edge."""

    edge_key: str
    edge_type: str
    src_node_key: str
    dst_node_key: str
    src_label: str
    dst_label: str
    normal_count: int
    violation_count: int
    last_seen_ts: str | None
    evidence_refs: list[str] = field(default_factory=list)

    @property
    def total_count(self) -> int:
        """Return the total number of normal and violation observations."""
        return self.normal_count + self.violation_count

    @property
    def violation_rate(self) -> float:
        """Return violation_count divided by total_count."""
        if self.total_count == 0:
            return 0.0
        return self.violation_count / self.total_count


class AuthorizationGraphQuery:
    """Read-only query facade for a graph snapshot."""

    def __init__(self, snapshot: GraphSnapshot) -> None:
        """Create queries over an immutable graph snapshot."""
        self.snapshot = snapshot

    def top_normal_edges(
        self,
        limit: int = 10,
        edge_type: str | None = None,
        min_normal_count: int = 1,
    ) -> list[EdgeQueryResult]:
        """Return high-frequency normal edges with no violation evidence."""
        results = [
            self._to_result(edge)
            for edge in self._iter_edges(edge_type=edge_type)
            if edge.weight.normal_count >= min_normal_count
            and edge.weight.violation_count == 0
        ]
        return sorted(
            results,
            key=lambda item: (item.normal_count, item.last_seen_ts or ""),
            reverse=True,
        )[:limit]

    def violation_edges(
        self,
        limit: int = 10,
        edge_type: str | None = None,
        min_violation_count: int = 1,
    ) -> list[EdgeQueryResult]:
        """Return edges that have violation evidence."""
        results = [
            self._to_result(edge)
            for edge in self._iter_edges(edge_type=edge_type)
            if edge.weight.violation_count >= min_violation_count
        ]
        return sorted(
            results,
            key=lambda item: (
                item.violation_count,
                item.violation_rate,
                item.last_seen_ts or "",
            ),
            reverse=True,
        )[:limit]

    def path_risk_edges(self, limit: int = 10) -> list[EdgeQueryResult]:
        """Return path_hash -> risk_event edges for known violation paths."""
        return self.violation_edges(limit=limit, edge_type="path_risk")

    def evidence_refs_for_edge(self, edge_key: str) -> list[str]:
        """Return evidence refs for one edge key."""
        edge = self.snapshot.edges.get(edge_key)
        if edge is None:
            return []
        return list(edge.weight.evidence_refs)

    def edges_for_evidence(self, event_id: str) -> list[EdgeQueryResult]:
        """Return all edges that reference one trace event id."""
        results = [
            self._to_result(edge)
            for edge in self.snapshot.edges.values()
            if event_id in edge.weight.evidence_refs
        ]
        return sorted(results, key=lambda item: item.edge_key)

    def incident_edges(
        self,
        node_key: str,
        edge_type: str | None = None,
    ) -> list[EdgeQueryResult]:
        """Return incoming and outgoing edges for one node key."""
        results = [
            self._to_result(edge)
            for edge in self._iter_edges(edge_type=edge_type)
            if edge.src_node_key == node_key or edge.dst_node_key == node_key
        ]
        return sorted(results, key=lambda item: item.edge_key)

    def _iter_edges(self, edge_type: str | None = None) -> list[GraphEdge]:
        """Return edges, optionally filtered by type."""
        if edge_type is None:
            return list(self.snapshot.edges.values())
        return [
            edge for edge in self.snapshot.edges.values() if edge.edge_type == edge_type
        ]

    def _to_result(self, edge: GraphEdge) -> EdgeQueryResult:
        """Convert a graph edge into a stable query result."""
        src_node = self._node_or_unknown(edge.src_node_key)
        dst_node = self._node_or_unknown(edge.dst_node_key)
        return EdgeQueryResult(
            edge_key=edge.edge_key,
            edge_type=edge.edge_type,
            src_node_key=edge.src_node_key,
            dst_node_key=edge.dst_node_key,
            src_label=src_node.label,
            dst_label=dst_node.label,
            normal_count=edge.weight.normal_count,
            violation_count=edge.weight.violation_count,
            last_seen_ts=edge.weight.last_seen_ts,
            evidence_refs=list(edge.weight.evidence_refs),
        )

    def _node_or_unknown(self, node_key: str) -> GraphNode:
        """Return an existing node or a synthetic unknown node."""
        node = self.snapshot.nodes.get(node_key)
        if node is not None:
            return node
        return GraphNode(node_key=node_key, node_type="unknown", label="unknown")
