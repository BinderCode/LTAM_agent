"""Tests for trusted trace schema and storage.

These tests cover stage 2.1 and 2.2 only: trusted trace records and JSONL
storage. They do not construct authorization graph nodes or edges.
"""

import pytest

from ltam.innovation_1_personal_authorization_graph.trusted_trace_schema import (
    TraceValidationError,
    TrustedTraceEvent,
)
from ltam.innovation_1_personal_authorization_graph.trusted_trace_store import (
    TrustedTraceStore,
)


def test_trace_event_can_represent_action_and_violation() -> None:
    """Verify action and violation trace records keep concrete evidence."""
    action = TrustedTraceEvent(
        event_id="evt_001",
        user_id="user_a",
        task_id="task_001",
        task_type="travel_booking",
        agent_id="travel-agent-2",
        agent_role="travel-agent",
        event_type="action",
        timestamp="2026-06-11T00:00:00Z",
        token_id="act_001",
        receipt_id="rcpt_001",
        action_type="http_get",
        resource_label="internal_metadata",
        resource_selector_hash="hash_path_a",
        destination_class="local_http",
        params_hash="hash_params_a",
        lineage_hash="lineage_a",
        signature="sig_a",
    )
    violation = TrustedTraceEvent(
        **{
            **action.to_dict(),
            "event_id": "evt_002",
            "event_type": "violation",
            "label": "violation",
            "token_id": "act_002",
        }
    )

    assert action.to_dict()["resource_selector_hash"] == "hash_path_a"
    assert violation.label == "violation"
    assert TrustedTraceEvent.from_dict(action.to_dict()) == action


def test_delegation_requires_target_agent_role() -> None:
    """Verify delegation traces must include a target agent role."""
    with pytest.raises(TraceValidationError):
        TrustedTraceEvent(
            event_id="evt_bad",
            user_id="user_a",
            task_id="task_001",
            task_type="travel_booking",
            agent_id="coordinator-1",
            agent_role="coordinator",
            event_type="delegation",
            timestamp="2026-06-11T00:00:00Z",
        )


def test_trace_store_append_read_and_query(tmp_path) -> None:
    """Verify JSONL trace store can append, read, and query events."""
    store = TrustedTraceStore(tmp_path / "trusted_trace_events.jsonl")
    delegation = TrustedTraceEvent(
        event_id="evt_001",
        user_id="user_a",
        task_id="task_001",
        task_type="travel_booking",
        agent_id="coordinator-1",
        agent_role="coordinator",
        event_type="delegation",
        timestamp="2026-06-11T00:00:00Z",
        token_id="del_001",
        target_agent_id="travel-agent-2",
        target_agent_role="travel-agent",
    )
    action = TrustedTraceEvent(
        event_id="evt_002",
        user_id="user_a",
        task_id="task_001",
        task_type="travel_booking",
        agent_id="travel-agent-2",
        agent_role="travel-agent",
        event_type="action",
        timestamp="2026-06-11T00:00:01Z",
        token_id="act_001",
        action_type="message_send",
        resource_label="peer_response",
        destination_class="coordinator",
    )

    store.extend([delegation, action])

    assert store.get_by_event_id("evt_001") == delegation
    assert store.query(event_type="action") == [action]
    assert store.query(agent_role="coordinator") == [delegation]
