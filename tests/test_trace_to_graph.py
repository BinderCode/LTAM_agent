"""Tests for projecting trusted trace events into the minimal graph."""

from ltam.innovation_1_personal_authorization_graph.trace_to_graph import (
    TraceToGraphProjector,
)
from ltam.innovation_1_personal_authorization_graph.trusted_trace_schema import (
    TrustedTraceEvent,
)


def _base_event(**overrides: object) -> TrustedTraceEvent:
    """Build a minimal trusted trace event for projection tests."""
    data = {
        "event_id": "evt_001",
        "user_id": "user_a",
        "task_id": "task_001",
        "task_type": "document_review",
        "agent_id": "agent_reader_1",
        "agent_role": "reader_agent",
        "event_type": "llm_plan",
        "timestamp": "2026-06-11T00:00:00Z",
    }
    data.update(overrides)
    return TrustedTraceEvent(**data)


def test_llm_plan_projects_task_agent_edge() -> None:
    """Verify llm_plan creates only the task_agent participation edge."""
    projector = TraceToGraphProjector()
    event = _base_event()

    edges = projector.project_event(event)

    assert len(edges) == 1
    assert edges[0].edge_type == "task_agent"
    assert projector.graph.node_count() == 2
    assert projector.graph.edge_count() == 1


def test_delegation_projects_agent_to_agent_edge() -> None:
    """Verify delegation creates task_agent and delegation edges."""
    projector = TraceToGraphProjector()
    event = _base_event(
        event_id="evt_002",
        event_type="delegation",
        target_agent_id="agent_writer_1",
        target_agent_role="writer_agent",
    )

    edges = projector.project_event(event)

    assert [edge.edge_type for edge in edges] == ["task_agent", "delegation"]
    assert projector.graph.edge_count() == 2


def test_action_projects_minimal_action_path() -> None:
    """Verify action creates task, agent, resource, and destination edges."""
    projector = TraceToGraphProjector()
    event = _base_event(
        event_id="evt_003",
        event_type="action",
        action_type="read_file",
        resource_label="internal_doc",
        destination_class="local_agent_memory",
    )

    edges = projector.project_event(event)

    assert [edge.edge_type for edge in edges] == [
        "task_agent",
        "agent_action",
        "action_resource",
        "resource_destination",
    ]
    assert projector.graph.edge_count() == 4


def test_violation_adds_path_risk_edge_and_merges_counts() -> None:
    """Verify repeated violation semantics merge while preserving evidence."""
    projector = TraceToGraphProjector()
    first = _base_event(
        event_id="evt_004",
        event_type="violation",
        label="violation",
        action_type="send_email",
        resource_label="customer_data",
        destination_class="external_domain",
        lineage_hash="lineage_abc",
        metadata={"risk_event": "data_exfiltration"},
    )
    second = _base_event(
        event_id="evt_005",
        event_type="violation",
        label="violation",
        action_type="send_email",
        resource_label="customer_data",
        destination_class="external_domain",
        lineage_hash="lineage_abc",
        metadata={"risk_event": "data_exfiltration"},
    )

    projector.project_events([first, second])
    snapshot = projector.graph.snapshot()
    path_edges = [
        edge for edge in snapshot.edges.values() if edge.edge_type == "path_risk"
    ]

    assert len(path_edges) == 1
    assert path_edges[0].weight.violation_count == 2
    assert path_edges[0].weight.evidence_refs == ["evt_004", "evt_005"]


def test_receipt_and_feedback_are_not_projected_yet() -> None:
    """Verify nonprojected evidence events remain outside the minimal graph."""
    projector = TraceToGraphProjector()
    receipt = _base_event(event_id="evt_006", event_type="receipt")
    feedback = _base_event(event_id="evt_007", event_type="feedback")

    projector.project_events([receipt, feedback])

    assert projector.graph.node_count() == 0
    assert projector.graph.edge_count() == 0
