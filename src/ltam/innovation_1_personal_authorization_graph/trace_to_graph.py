"""Trusted trace to authorization graph projection.

This module belongs to innovation 1. It converts concrete TrustedTraceEvent
records into mergeable Personal Authorization Graph edges while preserving
evidence references back to the original trace table. It does not store graphs,
query risk, or make enforcement decisions.
"""

from __future__ import annotations

from collections.abc import Iterable

from ltam.innovation_1_personal_authorization_graph.authorization_graph import (
    PersonalAuthorizationGraph,
)
from ltam.innovation_1_personal_authorization_graph.graph_schema import GraphEdge
from ltam.innovation_1_personal_authorization_graph.node_key import (
    NodeKey,
    action_node_key,
    destination_node_key,
    resource_node_key,
    risk_event_node_key,
    source_agent_node_key,
    target_agent_node_key,
    task_node_key,
)
from ltam.innovation_1_personal_authorization_graph.trusted_trace_schema import (
    TrustedTraceEvent,
)


GRAPH_PROJECTED_EVENT_TYPES = {"llm_plan", "delegation", "action", "violation"}


class TraceToGraphProjector:
    """Project trusted trace events into a minimal authorization graph."""

    def __init__(self, graph: PersonalAuthorizationGraph | None = None) -> None:
        """Create a projector with an optional existing graph."""
        self.graph = graph or PersonalAuthorizationGraph()

    def project_event(self, event: TrustedTraceEvent) -> list[GraphEdge]:
        """Project one trace event and return edges observed for that event."""
        if event.event_type not in GRAPH_PROJECTED_EVENT_TYPES:
            return []
        if event.event_type == "llm_plan":
            return [self._observe_task_agent(event)]
        if event.event_type == "delegation":
            return [
                self._observe_task_agent(event),
                self._observe_delegation(event),
            ]
        return self._project_action_like_event(event)

    def project_events(self, events: Iterable[TrustedTraceEvent]) -> PersonalAuthorizationGraph:
        """Project many trace events and return the updated graph."""
        for event in events:
            self.project_event(event)
        return self.graph

    def _project_action_like_event(self, event: TrustedTraceEvent) -> list[GraphEdge]:
        """Project action and violation events into the action-resource path."""
        edges = [
            self._observe_task_agent(event),
            self._observe_agent_action(event),
            self._observe_action_resource(event),
            self._observe_resource_destination(event),
        ]
        if event.label == "violation" or event.event_type == "violation":
            edges.append(self._observe_path_risk(event))
        return edges

    def _observe_task_agent(self, event: TrustedTraceEvent) -> GraphEdge:
        """Observe task_type -> agent_role participation."""
        return self.graph.observe_edge(
            "task_agent",
            task_node_key(event),
            source_agent_node_key(event),
            event.event_id,
            event.label,
            event.timestamp,
        )

    def _observe_delegation(self, event: TrustedTraceEvent) -> GraphEdge:
        """Observe source agent_role -> target agent_role delegation."""
        return self.graph.observe_edge(
            "delegation",
            source_agent_node_key(event),
            target_agent_node_key(event),
            event.event_id,
            event.label,
            event.timestamp,
        )

    def _observe_agent_action(self, event: TrustedTraceEvent) -> GraphEdge:
        """Observe agent_role -> action_type execution intent."""
        return self.graph.observe_edge(
            "agent_action",
            source_agent_node_key(event),
            action_node_key(event),
            event.event_id,
            event.label,
            event.timestamp,
        )

    def _observe_action_resource(self, event: TrustedTraceEvent) -> GraphEdge:
        """Observe action_type -> resource_label access."""
        return self.graph.observe_edge(
            "action_resource",
            action_node_key(event),
            resource_node_key(event),
            event.event_id,
            event.label,
            event.timestamp,
        )

    def _observe_resource_destination(self, event: TrustedTraceEvent) -> GraphEdge:
        """Observe resource_label -> destination_class data flow."""
        return self.graph.observe_edge(
            "resource_destination",
            resource_node_key(event),
            destination_node_key(event),
            event.event_id,
            event.label,
            event.timestamp,
        )

    def _observe_path_risk(self, event: TrustedTraceEvent) -> GraphEdge:
        """Observe path_hash -> risk_event linkage for a violation trace."""
        path_key = event.metadata.get("path_hash") or event.lineage_hash
        path_key = path_key or event.branch_id or event.event_id
        return self.graph.observe_edge(
            "path_risk",
            NodeKey("path", str(path_key), security_level="high"),
            risk_event_node_key(event),
            event.event_id,
            "violation",
            event.timestamp,
        )
