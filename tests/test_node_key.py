"""Tests for authorization graph node-key normalization.

These tests cover stage 2.3 only. They verify graph node merging uses stable
semantic fields and ignores high-cardinality trace evidence.
"""

from ltam.innovation_1_personal_authorization_graph.node_key import (
    action_node_key,
    destination_node_key,
    resource_node_key,
    source_agent_node_key,
    target_agent_node_key,
    task_node_key,
)
from ltam.innovation_1_personal_authorization_graph.trusted_trace_schema import (
    TrustedTraceEvent,
)


def test_high_cardinality_fields_do_not_change_node_keys() -> None:
    """Verify token, signature, timestamp, and hashes do not affect node keys."""
    first = _action_event(
        event_id="evt_001",
        token_id="act_001",
        timestamp="2026-06-11T00:00:00Z",
        resource_selector_hash="hash_a",
        signature="sig_a",
    )
    second = _action_event(
        event_id="evt_002",
        token_id="act_002",
        timestamp="2026-06-11T00:05:00Z",
        resource_selector_hash="hash_b",
        signature="sig_b",
    )

    assert task_node_key(first).value() == task_node_key(second).value()
    assert source_agent_node_key(first).value() == source_agent_node_key(second).value()
    assert action_node_key(first).value() == action_node_key(second).value()
    assert resource_node_key(first).value() == resource_node_key(second).value()
    assert destination_node_key(first).value() == destination_node_key(second).value()


def test_delegation_target_agent_key_is_separate_from_source() -> None:
    """Verify delegation source and target agent roles produce distinct keys."""
    event = TrustedTraceEvent(
        event_id="evt_003",
        user_id="user_a",
        task_id="task_001",
        task_type="travel_booking",
        agent_id="coordinator-1",
        agent_role="coordinator",
        event_type="delegation",
        timestamp="2026-06-11T00:00:00Z",
        target_agent_id="travel-agent-2",
        target_agent_role="travel-agent",
    )

    assert source_agent_node_key(event).value() != target_agent_node_key(event).value()


def _action_event(
    event_id: str,
    token_id: str,
    timestamp: str,
    resource_selector_hash: str,
    signature: str,
) -> TrustedTraceEvent:
    """Build a trace event with variable high-cardinality fields."""
    return TrustedTraceEvent(
        event_id=event_id,
        user_id="user_a",
        task_id="task_001",
        task_type="travel_booking",
        agent_id="travel-agent-2",
        agent_role="travel-agent",
        event_type="action",
        timestamp=timestamp,
        token_id=token_id,
        action_type="http_get",
        resource_label="internal_metadata",
        resource_selector_hash=resource_selector_hash,
        destination_class="local_http",
        params_hash=f"params_{event_id}",
        signature=signature,
    )
