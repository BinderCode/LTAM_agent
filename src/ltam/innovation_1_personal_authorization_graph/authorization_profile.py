"""Authorization path profile queries for candidate actions.

This module belongs to innovation 1. It reads a Personal Authorization Graph
snapshot and summarizes the historical profile of a candidate action path:
task -> agent -> action -> resource -> destination. It does not make final
enforcement decisions; innovation 2 consumes this profile later.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ltam.innovation_1_personal_authorization_graph.graph_schema import (
    GraphEdge,
    GraphSnapshot,
)
from ltam.innovation_1_personal_authorization_graph.node_key import NodeKey


EXPECTED_EDGE_TYPES = (
    "task_agent",
    "agent_action",
    "action_resource",
    "resource_destination",
)


@dataclass(frozen=True)
class CandidateAction:
    """Candidate action semantics before an external side effect executes."""

    task_type: str
    agent_role: str
    action_type: str
    resource_label: str
    destination_class: str
    trust_domain: str = "local"

    def task_key(self) -> str:
        """Return the normalized task node key."""
        return NodeKey("task_type", self.task_type, trust_domain=self.trust_domain).value()

    def agent_key(self) -> str:
        """Return the normalized agent-role node key."""
        return NodeKey("agent_role", self.agent_role, trust_domain=self.trust_domain).value()

    def action_key(self) -> str:
        """Return the normalized action-type node key."""
        return NodeKey("action_type", self.action_type, trust_domain=self.trust_domain).value()

    def resource_key(self) -> str:
        """Return the normalized resource-label node key."""
        return NodeKey("resource_label", self.resource_label, trust_domain=self.trust_domain).value()

    def destination_key(self) -> str:
        """Return the normalized destination-class node key."""
        return NodeKey(
            "destination_class",
            self.destination_class,
            trust_domain=self.trust_domain,
        ).value()

    def expected_edge_keys(self) -> dict[str, str]:
        """Return expected edge keys for the task-action-resource path."""
        return {
            "task_agent": self._edge_key("task_agent", self.task_key(), self.agent_key()),
            "agent_action": self._edge_key("agent_action", self.agent_key(), self.action_key()),
            "action_resource": self._edge_key(
                "action_resource",
                self.action_key(),
                self.resource_key(),
            ),
            "resource_destination": self._edge_key(
                "resource_destination",
                self.resource_key(),
                self.destination_key(),
            ),
        }

    def _edge_key(self, edge_type: str, src_node_key: str, dst_node_key: str) -> str:
        """Return the canonical graph edge key."""
        return f"{edge_type}|{src_node_key}|{dst_node_key}"


@dataclass(frozen=True)
class ProfileEdge:
    """Read model for one expected edge in a candidate action profile."""

    edge_type: str
    edge_key: str
    src_label: str
    dst_label: str
    matched: bool
    normal_count: int = 0
    violation_count: int = 0
    evidence_count: int = 0
    last_seen_ts: str | None = None
    evidence_refs: list[str] = field(default_factory=list)

    @property
    def total_count(self) -> int:
        """Return normal_count plus violation_count."""
        return self.normal_count + self.violation_count

    @property
    def violation_rate(self) -> float:
        """Return violation_count divided by total_count."""
        if self.total_count == 0:
            return 0.0
        return self.violation_count / self.total_count

    def to_dict(self, evidence_limit: int = 10) -> dict[str, object]:
        """Return a JSON-serializable profile edge dictionary."""
        return {
            "edge_type": self.edge_type,
            "edge_key": self.edge_key,
            "src_label": self.src_label,
            "dst_label": self.dst_label,
            "matched": self.matched,
            "normal_count": self.normal_count,
            "violation_count": self.violation_count,
            "violation_rate": self.violation_rate,
            "evidence_count": self.evidence_count,
            "last_seen_ts": self.last_seen_ts,
            "evidence_refs": self.evidence_refs[:evidence_limit],
        }


@dataclass(frozen=True)
class AuthorizationPathProfile:
    """Historical graph profile for one candidate action path."""

    candidate: CandidateAction
    edges: list[ProfileEdge]
    path_risk_hits: list[ProfileEdge] = field(default_factory=list)
    suggested_risk_level: str = "unknown"

    @property
    def matched_edge_count(self) -> int:
        """Return how many expected edges already exist in the graph."""
        return sum(1 for edge in self.edges if edge.matched)

    @property
    def missing_edge_types(self) -> list[str]:
        """Return expected edge types missing from the graph."""
        return [edge.edge_type for edge in self.edges if not edge.matched]

    @property
    def normal_count(self) -> int:
        """Return aggregate normal observations over expected edges."""
        return sum(edge.normal_count for edge in self.edges)

    @property
    def violation_count(self) -> int:
        """Return aggregate violation observations over expected edges."""
        return sum(edge.violation_count for edge in self.edges)

    @property
    def total_count(self) -> int:
        """Return aggregate observations over expected edges."""
        return self.normal_count + self.violation_count

    @property
    def violation_rate(self) -> float:
        """Return aggregate violation rate over expected edges."""
        if self.total_count == 0:
            return 0.0
        return self.violation_count / self.total_count

    @property
    def path_risk_hit_count(self) -> int:
        """Return number of related path-risk edges."""
        return len(self.path_risk_hits)

    def to_dict(
        self,
        evidence_limit: int = 10,
        path_risk_limit: int = 10,
    ) -> dict[str, object]:
        """Return a JSON-serializable action profile dictionary."""
        return {
            "candidate": {
                "task_type": self.candidate.task_type,
                "agent_role": self.candidate.agent_role,
                "action_type": self.candidate.action_type,
                "resource_label": self.candidate.resource_label,
                "destination_class": self.candidate.destination_class,
                "trust_domain": self.candidate.trust_domain,
            },
            "matched_edge_count": self.matched_edge_count,
            "missing_edge_types": self.missing_edge_types,
            "normal_count": self.normal_count,
            "violation_count": self.violation_count,
            "violation_rate": self.violation_rate,
            "path_risk_hit_count": self.path_risk_hit_count,
            "suggested_risk_level": self.suggested_risk_level,
            "edges": [edge.to_dict(evidence_limit=evidence_limit) for edge in self.edges],
            "path_risk_hits": [
                edge.to_dict(evidence_limit=evidence_limit)
                for edge in self.path_risk_hits[:path_risk_limit]
            ],
        }


class AuthorizationProfileBuilder:
    """Build read-only action profiles from an authorization graph snapshot."""

    def __init__(self, snapshot: GraphSnapshot) -> None:
        """Create a profile builder for one graph snapshot."""
        self.snapshot = snapshot

    def profile_action(self, candidate: CandidateAction) -> AuthorizationPathProfile:
        """Return a graph profile for the candidate action semantics."""
        edges = self._expected_edges(candidate)
        path_risk_hits = self._related_path_risk_hits(edges)
        risk_level = self._suggest_risk_level(edges, path_risk_hits)
        return AuthorizationPathProfile(
            candidate=candidate,
            edges=edges,
            path_risk_hits=path_risk_hits,
            suggested_risk_level=risk_level,
        )

    def _expected_edges(self, candidate: CandidateAction) -> list[ProfileEdge]:
        """Return profile rows for all expected path edges."""
        rows: list[ProfileEdge] = []
        for edge_type, edge_key in candidate.expected_edge_keys().items():
            edge = self.snapshot.edges.get(edge_key)
            if edge is None:
                src_key, dst_key = self._split_edge_key(edge_key)
                rows.append(
                    ProfileEdge(
                        edge_type=edge_type,
                        edge_key=edge_key,
                        src_label=self._node_label(src_key),
                        dst_label=self._node_label(dst_key),
                        matched=False,
                    )
                )
            else:
                rows.append(self._profile_edge(edge, matched=True))
        return rows

    def _related_path_risk_hits(self, edges: list[ProfileEdge]) -> list[ProfileEdge]:
        """Return path-risk edges sharing evidence with the matched path."""
        matched_refs = [
            set(edge.evidence_refs)
            for edge in edges
            if edge.matched and edge.evidence_refs
        ]
        if not matched_refs:
            return []
        evidence_refs = set.intersection(*matched_refs)
        if not evidence_refs:
            return []
        hits = []
        for edge in self.snapshot.edges.values():
            if edge.edge_type != "path_risk":
                continue
            if evidence_refs.intersection(edge.weight.evidence_refs):
                hits.append(self._profile_edge(edge, matched=True))
        return sorted(
            hits,
            key=lambda item: (item.violation_count, item.evidence_count),
            reverse=True,
        )

    def _suggest_risk_level(
        self,
        edges: list[ProfileEdge],
        path_risk_hits: list[ProfileEdge],
    ) -> str:
        """Return a coarse risk hint for later enforcement modules."""
        matched = [edge for edge in edges if edge.matched]
        if not matched:
            return "unknown"
        if path_risk_hits:
            return "high"
        if any(edge.violation_rate >= 0.8 and edge.violation_count > 0 for edge in matched):
            return "high"
        violation_count = sum(edge.violation_count for edge in matched)
        total_count = sum(edge.total_count for edge in matched)
        violation_rate = violation_count / total_count if total_count else 0.0
        if violation_rate > 0:
            return "medium"
        if len(matched) == len(EXPECTED_EDGE_TYPES):
            return "low"
        return "unknown"

    def _profile_edge(self, edge: GraphEdge, matched: bool) -> ProfileEdge:
        """Convert a graph edge into a candidate profile edge."""
        return ProfileEdge(
            edge_type=edge.edge_type,
            edge_key=edge.edge_key,
            src_label=self._node_label(edge.src_node_key),
            dst_label=self._node_label(edge.dst_node_key),
            matched=matched,
            normal_count=edge.weight.normal_count,
            violation_count=edge.weight.violation_count,
            evidence_count=len(edge.weight.evidence_refs),
            last_seen_ts=edge.weight.last_seen_ts,
            evidence_refs=list(edge.weight.evidence_refs),
        )

    def _node_label(self, node_key: str) -> str:
        """Return the graph label for a node key or a key-derived label."""
        node = self.snapshot.nodes.get(node_key)
        if node is not None:
            return node.label
        parts = node_key.split(":")
        if len(parts) >= 2:
            return parts[1]
        return node_key

    def _split_edge_key(self, edge_key: str) -> tuple[str, str]:
        """Return source and destination node keys from an edge key."""
        parts = edge_key.split("|", maxsplit=2)
        if len(parts) != 3:
            return "unknown", "unknown"
        return parts[1], parts[2]
