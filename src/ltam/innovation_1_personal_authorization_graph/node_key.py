"""Authorization graph node-key normalization.

This module converts raw trace fields into low-cardinality semantic node keys.
Only stable fields such as task type, agent role, action type, resource label,
destination class, and risk event should enter graph node keys. Concrete ids,
hashes, timestamps, signatures, and full parameters remain in the trusted trace
table or edge evidence.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ltam.innovation_1_personal_authorization_graph.trusted_trace_schema import (
    TrustedTraceEvent,
)


NODE_TYPES = {
    "task_type",
    "agent_role",
    "action_type",
    "resource_label",
    "destination_class",
    "risk_event",
    "path",
}


@dataclass(frozen=True)
class NodeKey:
    """Stable semantic graph node key used for node merging."""

    node_type: str
    label: str
    security_level: str = "normal"
    trust_domain: str = "local"

    def __post_init__(self) -> None:
        """Validate and normalize key fields."""
        if self.node_type not in NODE_TYPES:
            raise ValueError(f"unsupported node_type: {self.node_type}")
        object.__setattr__(self, "label", normalize_label(self.label))
        object.__setattr__(self, "security_level", normalize_label(self.security_level))
        object.__setattr__(self, "trust_domain", normalize_label(self.trust_domain))

    def value(self) -> str:
        """Return the compact string representation used as a graph key."""
        return f"{self.node_type}:{self.label}:{self.security_level}:{self.trust_domain}"


def normalize_label(value: str | None) -> str:
    """Normalize raw labels into stable lowercase tokens."""
    if value is None or str(value).strip() == "":
        return "unknown"
    lowered = str(value).strip().lower()
    return re.sub(r"[^a-z0-9_.*-]+", "_", lowered).strip("_") or "unknown"


def task_node_key(event: TrustedTraceEvent) -> NodeKey:
    """Return a task_type node key from a trace event."""
    return NodeKey("task_type", event.task_type)


def source_agent_node_key(event: TrustedTraceEvent) -> NodeKey:
    """Return the source agent_role node key from a trace event."""
    return NodeKey("agent_role", event.agent_role)


def target_agent_node_key(event: TrustedTraceEvent) -> NodeKey:
    """Return the target agent_role node key for a delegation trace event."""
    return NodeKey("agent_role", event.target_agent_role)


def action_node_key(event: TrustedTraceEvent) -> NodeKey:
    """Return the action_type node key from an action or violation event."""
    return NodeKey("action_type", event.action_type)


def resource_node_key(event: TrustedTraceEvent) -> NodeKey:
    """Return the resource_label node key from an action or violation event."""
    return NodeKey("resource_label", event.resource_label)


def destination_node_key(event: TrustedTraceEvent) -> NodeKey:
    """Return the destination_class node key from an action or violation event."""
    return NodeKey("destination_class", event.destination_class)


def risk_event_node_key(event: TrustedTraceEvent) -> NodeKey:
    """Return a risk_event node key for a risky or violation event."""
    label = event.metadata.get("risk_event") or f"{event.event_type}:{event.label}"
    return NodeKey("risk_event", str(label), security_level="high")
