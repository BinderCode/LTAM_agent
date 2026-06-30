"""Visualization style definitions.

This module belongs to the LTAM visualization layer. It maps graph node and edge
semantics to display colors, edge widths, and risk highlighting. It does not
read traces, update graphs, or make enforcement decisions.
"""

from __future__ import annotations


NODE_COLORS = {
    "task_type": "#DDEBFF",
    "agent_role": "#E3F8E6",
    "action_type": "#FFF2CC",
    "resource_label": "#FCE4D6",
    "destination_class": "#EADCF8",
    "risk_event": "#F8D7DA",
    "path": "#F3F3F3",
    "unknown": "#EEEEEE",
}

EDGE_COLORS = {
    "task_agent": "#4A78B8",
    "delegation": "#6AA84F",
    "agent_action": "#BF9000",
    "action_resource": "#CC6B2C",
    "resource_destination": "#8E5EA2",
    "path_risk": "#CC0000",
}


def node_color(node_type: str) -> str:
    """Return the display color for a node type."""
    return NODE_COLORS.get(node_type, NODE_COLORS["unknown"])


def edge_color(edge_type: str, violation_count: int = 0) -> str:
    """Return the display color for an edge type and risk state."""
    if violation_count > 0:
        return "#CC0000"
    return EDGE_COLORS.get(edge_type, "#777777")


def edge_width(normal_count: int, violation_count: int) -> float:
    """Return a bounded visual edge width based on observation counts."""
    total = normal_count + violation_count
    return min(1.0 + total ** 0.5 / 5.0, 6.0)
