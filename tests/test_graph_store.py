"""Tests for Personal Authorization Graph snapshot persistence."""

import json

import pytest

from ltam.innovation_1_personal_authorization_graph.authorization_graph import (
    PersonalAuthorizationGraph,
)
from ltam.innovation_1_personal_authorization_graph.graph_store import (
    GraphSnapshotStore,
    GraphStoreError,
)
from ltam.innovation_1_personal_authorization_graph.node_key import NodeKey


def _build_graph() -> PersonalAuthorizationGraph:
    """Build a small authorization graph for store tests."""
    graph = PersonalAuthorizationGraph()
    graph.observe_edge(
        "agent_action",
        NodeKey("agent_role", "reader_agent"),
        NodeKey("action_type", "read_file"),
        event_id="evt_001",
        label="benign",
        timestamp="2026-06-11T00:00:00Z",
    )
    graph.observe_edge(
        "agent_action",
        NodeKey("agent_role", "reader_agent"),
        NodeKey("action_type", "read_file"),
        event_id="evt_002",
        label="violation",
        timestamp="2026-06-11T00:01:00Z",
    )
    return graph


def test_save_and_load_graph_snapshot(tmp_path) -> None:
    """Verify graph snapshots round-trip through JSON storage."""
    graph = _build_graph()
    store = GraphSnapshotStore(tmp_path / "graph_snapshot.json")

    path = store.save_snapshot(graph.snapshot())
    loaded = store.load_snapshot()

    assert path.exists()
    assert store.exists()
    assert len(loaded.nodes) == 2
    assert len(loaded.edges) == 1
    edge = next(iter(loaded.edges.values()))
    assert edge.weight.normal_count == 1
    assert edge.weight.violation_count == 1
    assert edge.weight.evidence_refs == ["evt_001", "evt_002"]


def test_load_rejects_tampered_edge_key(tmp_path) -> None:
    """Verify snapshot loading rejects mismatched edge keys."""
    store = GraphSnapshotStore(tmp_path / "graph_snapshot.json")
    store.save_snapshot(_build_graph().snapshot())

    with store.snapshot_path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    edge_key = next(iter(payload["snapshot"]["edges"]))
    payload["snapshot"]["edges"][edge_key]["edge_key"] = "tampered"
    with store.snapshot_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle)

    with pytest.raises(GraphStoreError):
        store.load_snapshot()


def test_load_missing_snapshot_raises(tmp_path) -> None:
    """Verify missing snapshot files raise a clear store error."""
    store = GraphSnapshotStore(tmp_path / "missing.json")

    with pytest.raises(GraphStoreError):
        store.load_snapshot()
