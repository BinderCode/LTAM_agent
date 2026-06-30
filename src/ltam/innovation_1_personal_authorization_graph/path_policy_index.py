"""Allowlist and blocklist extraction from authorization path profiles.

This module belongs to innovation 1. It extracts explainable path-level
allowlist and blocklist candidates from a Personal Authorization Graph. The
output is a policy index for later innovation-2 enforcement, but this module
does not make online ALLOW or DENY decisions by itself.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Iterator

from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    AuthorizationPathProfile,
    AuthorizationProfileBuilder,
    CandidateAction,
)
from ltam.innovation_1_personal_authorization_graph.graph_schema import (
    GraphEdge,
    GraphSnapshot,
)


@dataclass(frozen=True)
class PathPolicyThresholds:
    """Thresholds for extracting path-level allowlist and blocklist entries."""

    allowlist_min_normal_support: int = 5
    allowlist_max_violation_rate: float = 0.25
    blocklist_min_violation_support: int = 5
    blocklist_min_violation_rate: float = 0.5
    blocklist_min_path_risk_hits: int = 1


@dataclass(frozen=True)
class PathPolicyRule:
    """One explainable path-level rule candidate."""

    list_type: str
    path_id: str
    candidate: CandidateAction
    reason: str
    normal_count: int
    violation_count: int
    violation_rate: float
    normal_support: int
    violation_support: int
    path_risk_hit_count: int
    suggested_risk_level: str
    matched_edge_keys: list[str] = field(default_factory=list)
    path_risk_labels: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-serializable rule dictionary."""
        return {
            "list_type": self.list_type,
            "path_id": self.path_id,
            "candidate": {
                "task_type": self.candidate.task_type,
                "agent_role": self.candidate.agent_role,
                "action_type": self.candidate.action_type,
                "resource_label": self.candidate.resource_label,
                "destination_class": self.candidate.destination_class,
                "trust_domain": self.candidate.trust_domain,
            },
            "reason": self.reason,
            "normal_count": self.normal_count,
            "violation_count": self.violation_count,
            "violation_rate": self.violation_rate,
            "normal_support": self.normal_support,
            "violation_support": self.violation_support,
            "path_risk_hit_count": self.path_risk_hit_count,
            "suggested_risk_level": self.suggested_risk_level,
            "matched_edge_keys": list(self.matched_edge_keys),
            "path_risk_labels": list(self.path_risk_labels),
        }


@dataclass(frozen=True)
class PathPolicyIndex:
    """Extracted normal allowlist and risk blocklist candidates."""

    thresholds: PathPolicyThresholds
    allowlist: list[PathPolicyRule] = field(default_factory=list)
    blocklist: list[PathPolicyRule] = field(default_factory=list)
    candidate_path_count: int = 0

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-serializable policy index dictionary."""
        return {
            "thresholds": {
                "allowlist_min_normal_support": self.thresholds.allowlist_min_normal_support,
                "allowlist_max_violation_rate": self.thresholds.allowlist_max_violation_rate,
                "blocklist_min_violation_support": self.thresholds.blocklist_min_violation_support,
                "blocklist_min_violation_rate": self.thresholds.blocklist_min_violation_rate,
                "blocklist_min_path_risk_hits": self.thresholds.blocklist_min_path_risk_hits,
            },
            "candidate_path_count": self.candidate_path_count,
            "allowlist_count": len(self.allowlist),
            "blocklist_count": len(self.blocklist),
            "allowlist": [rule.to_dict() for rule in self.allowlist],
            "blocklist": [rule.to_dict() for rule in self.blocklist],
        }


class PathPolicyIndexBuilder:
    """Build path-level allowlist and blocklist candidates from a graph."""

    def __init__(self, snapshot: GraphSnapshot) -> None:
        """Create an index builder for one graph snapshot."""
        self.snapshot = snapshot
        self.profile_builder = AuthorizationProfileBuilder(snapshot)

    def build(
        self,
        thresholds: PathPolicyThresholds | None = None,
        max_allowlist: int = 200,
        max_blocklist: int = 200,
    ) -> PathPolicyIndex:
        """Extract path-level allowlist and blocklist candidates."""
        active_thresholds = thresholds or PathPolicyThresholds()
        allowlist: list[PathPolicyRule] = []
        blocklist: list[PathPolicyRule] = []
        candidate_count = 0
        for candidate in self.iter_candidate_actions():
            candidate_count += 1
            profile = self.profile_builder.profile_action(candidate)
            allow_rule = self._allowlist_rule(profile, active_thresholds)
            if allow_rule is not None:
                allowlist.append(allow_rule)
                continue
            block_rule = self._blocklist_rule(profile, active_thresholds)
            if block_rule is not None:
                blocklist.append(block_rule)
        return PathPolicyIndex(
            thresholds=active_thresholds,
            allowlist=self._rank_allowlist(allowlist)[:max_allowlist],
            blocklist=self._rank_blocklist(blocklist)[:max_blocklist],
            candidate_path_count=candidate_count,
        )

    def iter_candidate_actions(self) -> Iterator[CandidateAction]:
        """Yield candidate action paths joined from graph edge layers."""
        task_agent_edges = [
            edge for edge in self.snapshot.edges.values() if edge.edge_type == "task_agent"
        ]
        agent_action = self._edge_index("agent_action")
        action_resource = self._edge_index("action_resource")
        resource_destination = self._edge_index("resource_destination")
        seen: set[str] = set()
        for task_agent in task_agent_edges:
            for agent_edge in agent_action.get(task_agent.dst_node_key, []):
                for resource_edge in action_resource.get(agent_edge.dst_node_key, []):
                    for destination_edge in resource_destination.get(resource_edge.dst_node_key, []):
                        candidate = CandidateAction(
                            task_type=self._node_label(task_agent.src_node_key),
                            agent_role=self._node_label(task_agent.dst_node_key),
                            action_type=self._node_label(agent_edge.dst_node_key),
                            resource_label=self._node_label(resource_edge.dst_node_key),
                            destination_class=self._node_label(destination_edge.dst_node_key),
                        )
                        path_id = self.path_id(candidate)
                        if path_id in seen:
                            continue
                        seen.add(path_id)
                        yield candidate

    def path_id(self, candidate: CandidateAction) -> str:
        """Return a stable short hash for a candidate action path."""
        keys = candidate.expected_edge_keys()
        material = "|".join(keys[edge_type] for edge_type in sorted(keys))
        return hashlib.sha256(material.encode("utf-8")).hexdigest()[:16]

    def _allowlist_rule(
        self,
        profile: AuthorizationPathProfile,
        thresholds: PathPolicyThresholds,
    ) -> PathPolicyRule | None:
        """Return an allowlist rule if the profile is stable and benign."""
        if profile.missing_edge_types or profile.path_risk_hit_count:
            return None
        if self._violation_support(profile) > 0:
            return None
        normal_support = self._normal_support(profile)
        if normal_support < thresholds.allowlist_min_normal_support:
            return None
        if profile.violation_rate > thresholds.allowlist_max_violation_rate:
            return None
        return self._rule(
            list_type="normal_allowlist",
            profile=profile,
            reason="stable_normal_path",
        )

    def _blocklist_rule(
        self,
        profile: AuthorizationPathProfile,
        thresholds: PathPolicyThresholds,
    ) -> PathPolicyRule | None:
        """Return a blocklist rule if the profile is high-risk."""
        if profile.missing_edge_types:
            return None
        if profile.path_risk_hit_count >= thresholds.blocklist_min_path_risk_hits:
            return self._rule(
                list_type="risk_blocklist",
                profile=profile,
                reason="path_risk_hit",
            )
        violation_support = self._violation_support(profile)
        if (
            violation_support >= thresholds.blocklist_min_violation_support
            and profile.violation_rate >= thresholds.blocklist_min_violation_rate
        ):
            return self._rule(
                list_type="risk_blocklist",
                profile=profile,
                reason="high_frequency_violation_path",
            )
        return None

    def _rule(
        self,
        list_type: str,
        profile: AuthorizationPathProfile,
        reason: str,
    ) -> PathPolicyRule:
        """Create a path policy rule from a profile."""
        return PathPolicyRule(
            list_type=list_type,
            path_id=self.path_id(profile.candidate),
            candidate=profile.candidate,
            reason=reason,
            normal_count=profile.normal_count,
            violation_count=profile.violation_count,
            violation_rate=profile.violation_rate,
            normal_support=self._normal_support(profile),
            violation_support=self._violation_support(profile),
            path_risk_hit_count=profile.path_risk_hit_count,
            suggested_risk_level="low"
            if list_type == "normal_allowlist"
            else profile.suggested_risk_level,
            matched_edge_keys=[edge.edge_key for edge in profile.edges if edge.matched],
            path_risk_labels=sorted({edge.dst_label for edge in profile.path_risk_hits}),
        )

    def _normal_support(self, profile: AuthorizationPathProfile) -> int:
        """Return conservative normal support across all matched path edges."""
        if profile.missing_edge_types:
            return 0
        return min(edge.normal_count for edge in profile.edges)

    def _violation_support(self, profile: AuthorizationPathProfile) -> int:
        """Return conservative violation support across all matched path edges."""
        if profile.missing_edge_types:
            return 0
        return min(edge.violation_count for edge in profile.edges)

    def _rank_allowlist(self, rules: list[PathPolicyRule]) -> list[PathPolicyRule]:
        """Rank stable normal paths by conservative support."""
        return sorted(
            rules,
            key=lambda item: (item.normal_support, item.normal_count, item.path_id),
            reverse=True,
        )

    def _rank_blocklist(self, rules: list[PathPolicyRule]) -> list[PathPolicyRule]:
        """Rank risky paths by path-risk hits and violation support."""
        return sorted(
            rules,
            key=lambda item: (
                item.path_risk_hit_count,
                item.violation_support,
                item.violation_rate,
                item.path_id,
            ),
            reverse=True,
        )

    def _edge_index(self, edge_type: str) -> dict[str, list[GraphEdge]]:
        """Return outgoing edges indexed by source node key."""
        index: dict[str, list[GraphEdge]] = {}
        for edge in self.snapshot.edges.values():
            if edge.edge_type != edge_type:
                continue
            index.setdefault(edge.src_node_key, []).append(edge)
        return index

    def _node_label(self, node_key: str) -> str:
        """Return a graph node label or a key-derived fallback label."""
        node = self.snapshot.nodes.get(node_key)
        if node is not None:
            return node.label
        parts = node_key.split(":")
        if len(parts) >= 2:
            return parts[1]
        return node_key
