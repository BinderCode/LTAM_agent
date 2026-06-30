"""Graph snapshot persistence layer.

This module belongs to innovation 1. It persists Personal Authorization Graph
snapshots as JSON files for repeatable experiments and visualization. It does
not implement sealed storage, rollback protection, graph queries, or security
decisions.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ltam.innovation_1_personal_authorization_graph.graph_schema import (
    EdgeWeight,
    GraphEdge,
    GraphNode,
    GraphSnapshot,
)


GRAPH_SNAPSHOT_SCHEMA_VERSION = 1


class GraphStoreError(ValueError):
    """Raised when a graph snapshot file is malformed."""


class GraphSnapshotStore:
    """Save and load Personal Authorization Graph snapshots."""

    def __init__(self, snapshot_path: str | Path) -> None:
        """Create a store bound to one JSON snapshot file."""
        self.snapshot_path = Path(snapshot_path)

    def save_snapshot(self, snapshot: GraphSnapshot) -> Path:
        """Write a graph snapshot to disk and return the output path."""
        self.snapshot_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema_version": GRAPH_SNAPSHOT_SCHEMA_VERSION,
            "snapshot": snapshot.to_dict(),
        }
        with self.snapshot_path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
        return self.snapshot_path

    def load_snapshot(self) -> GraphSnapshot:
        """Read a graph snapshot from disk and rebuild typed graph objects."""
        payload = self._read_payload()
        version = payload.get("schema_version")
        if version != GRAPH_SNAPSHOT_SCHEMA_VERSION:
            raise GraphStoreError(f"unsupported schema_version: {version}")
        snapshot_data = payload.get("snapshot")
        if not isinstance(snapshot_data, dict):
            raise GraphStoreError("snapshot must be an object")
        return self._snapshot_from_dict(snapshot_data)

    def exists(self) -> bool:
        """Return whether the snapshot file exists."""
        return self.snapshot_path.exists()

    def _read_payload(self) -> dict[str, Any]:
        """Read and validate the top-level snapshot payload."""
        if not self.snapshot_path.exists():
            raise GraphStoreError(f"snapshot not found: {self.snapshot_path}")
        with self.snapshot_path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        if not isinstance(payload, dict):
            raise GraphStoreError("snapshot file must contain a JSON object")
        return payload

    def _snapshot_from_dict(self, data: dict[str, Any]) -> GraphSnapshot:
        """Convert a JSON-decoded snapshot dictionary into graph objects."""
        node_data = data.get("nodes")
        edge_data = data.get("edges")
        if not isinstance(node_data, dict) or not isinstance(edge_data, dict):
            raise GraphStoreError("snapshot.nodes and snapshot.edges must be objects")
        nodes = {
            key: self._node_from_dict(key, value) for key, value in node_data.items()
        }
        edges = {
            key: self._edge_from_dict(key, value) for key, value in edge_data.items()
        }
        return GraphSnapshot(nodes=nodes, edges=edges)

    def _node_from_dict(self, stored_key: str, data: Any) -> GraphNode:
        """Convert one JSON node object into a GraphNode."""
        if not isinstance(data, dict):
            raise GraphStoreError(f"node must be an object: {stored_key}")
        node = GraphNode(
            node_key=str(data.get("node_key", "")),
            node_type=str(data.get("node_type", "")),
            label=str(data.get("label", "")),
            attributes=dict(data.get("attributes") or {}),
        )
        if node.node_key != stored_key:
            raise GraphStoreError(f"node key mismatch: {stored_key}")
        return node

    def _edge_from_dict(self, stored_key: str, data: Any) -> GraphEdge:
        """Convert one JSON edge object into a GraphEdge."""
        if not isinstance(data, dict):
            raise GraphStoreError(f"edge must be an object: {stored_key}")
        weight = self._weight_from_dict(data.get("weight") or {})
        edge = GraphEdge(
            edge_type=str(data.get("edge_type", "")),
            src_node_key=str(data.get("src_node_key", "")),
            dst_node_key=str(data.get("dst_node_key", "")),
            weight=weight,
        )
        if edge.edge_key != stored_key or data.get("edge_key") != stored_key:
            raise GraphStoreError(f"edge key mismatch: {stored_key}")
        return edge

    def _weight_from_dict(self, data: Any) -> EdgeWeight:
        """Convert one JSON weight object into an EdgeWeight."""
        if not isinstance(data, dict):
            raise GraphStoreError("edge weight must be an object")
        return EdgeWeight(
            normal_count=int(data.get("normal_count", 0)),
            violation_count=int(data.get("violation_count", 0)),
            last_seen_ts=data.get("last_seen_ts"),
            evidence_refs=list(data.get("evidence_refs") or []),
        )
