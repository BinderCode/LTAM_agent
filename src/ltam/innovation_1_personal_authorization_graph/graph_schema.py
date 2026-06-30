"""Personal Authorization Graph schemas.

This module defines the minimal graph node, edge, and edge-weight structures
for stage 2. It deliberately excludes complex feedback, time decay, risk score,
and stability score until the minimal trace-to-graph pipeline is verified.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


EDGE_TYPES = {
    "task_agent",
    "delegation",
    "agent_action",
    "action_resource",
    "resource_destination",
    "path_risk",
}


@dataclass(frozen=True)
class GraphNode:
    """Mergeable semantic node in the Personal Authorization Graph."""

    node_key: str
    node_type: str
    label: str
    attributes: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable node dictionary."""
        return {
            "node_key": self.node_key,
            "node_type": self.node_type,
            "label": self.label,
            "attributes": self.attributes,
        }


@dataclass
class EdgeWeight:
    """Minimal edge weight for stage 2 graph construction."""

    normal_count: int = 0
    violation_count: int = 0
    last_seen_ts: str | None = None
    evidence_refs: list[str] = field(default_factory=list)

    def observe(self, event_id: str, label: str, timestamp: str) -> None:
        """Update counts and evidence refs from one trace event."""
        if label == "violation":
            self.violation_count += 1
        else:
            self.normal_count += 1
        self.last_seen_ts = timestamp
        if event_id not in self.evidence_refs:
            self.evidence_refs.append(event_id)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable edge-weight dictionary."""
        return {
            "normal_count": self.normal_count,
            "violation_count": self.violation_count,
            "last_seen_ts": self.last_seen_ts,
            "evidence_refs": list(self.evidence_refs),
        }


@dataclass
class GraphEdge:
    """Mergeable directed edge with minimal weights and trace evidence."""

    edge_type: str
    src_node_key: str
    dst_node_key: str
    weight: EdgeWeight = field(default_factory=EdgeWeight)

    def __post_init__(self) -> None:
        """Validate edge type."""
        if self.edge_type not in EDGE_TYPES:
            raise ValueError(f"unsupported edge_type: {self.edge_type}")

    @property
    def edge_key(self) -> str:
        """Return the compact key used for edge merging."""
        return f"{self.edge_type}|{self.src_node_key}|{self.dst_node_key}"

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable edge dictionary."""
        return {
            "edge_key": self.edge_key,
            "edge_type": self.edge_type,
            "src_node_key": self.src_node_key,
            "dst_node_key": self.dst_node_key,
            "weight": self.weight.to_dict(),
        }


@dataclass(frozen=True)
class GraphSnapshot:
    """Serializable authorization graph snapshot for storage or visualization."""

    nodes: dict[str, GraphNode]
    edges: dict[str, GraphEdge]

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable graph snapshot."""
        return {
            "nodes": {key: node.to_dict() for key, node in self.nodes.items()},
            "edges": {key: edge.to_dict() for key, edge in self.edges.items()},
        }
