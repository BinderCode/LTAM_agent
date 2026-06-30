"""Tests for task-level trusted trace filtering.

These tests verify that plan-only tasks are excluded from experiment-quality
authorization graphs while action and multi-agent traces remain available.
"""

from ltam.innovation_1_personal_authorization_graph.trace_filter import (
    classify_task_chain,
    filter_plan_only_tasks,
)
from ltam.innovation_1_personal_authorization_graph.trusted_trace_schema import (
    TrustedTraceEvent,
)


def _event(**overrides: object) -> TrustedTraceEvent:
    """Build a valid trace event for filter tests."""
    data = {
        "event_id": "evt_plan",
        "user_id": "user_a",
        "task_id": "task_plan",
        "task_type": "document_review",
        "agent_id": "coordinator_1",
        "agent_role": "coordinator",
        "event_type": "llm_plan",
        "timestamp": "2026-06-11T00:00:00Z",
    }
    data.update(overrides)
    return TrustedTraceEvent(**data)


def test_classify_task_chain_categories() -> None:
    """Verify chain categories from event counts and role counts."""
    assert classify_task_chain({"llm_plan": 1}, 1) == "plan_only"
    assert classify_task_chain({"delegation": 1}, 2) == "delegation_without_action"
    assert classify_task_chain({"action": 1}, 1) == "action_only_single_agent"
    assert classify_task_chain({"action": 1}, 2) == "action_multi_agent"
    assert classify_task_chain({"violation": 1, "delegation": 1}, 2) == "action_multi_agent"


def test_filter_plan_only_tasks_removes_only_planning_chains() -> None:
    """Verify plan-only tasks are dropped and usable action chains remain."""
    plan = _event()
    single_agent_action = _event(
        event_id="evt_action",
        task_id="task_action",
        event_type="action",
        action_type="read_file",
        resource_label="public_doc",
        destination_class="local_agent",
    )
    multi_agent_plan = _event(
        event_id="evt_multi_plan",
        task_id="task_multi",
    )
    multi_agent_action = _event(
        event_id="evt_violation",
        task_id="task_multi",
        agent_id="writer_1",
        agent_role="writer_agent",
        event_type="violation",
        label="violation",
        action_type="send_email",
        resource_label="customer_data",
        destination_class="external_domain",
    )

    result = filter_plan_only_tasks(
        [plan, single_agent_action, multi_agent_plan, multi_agent_action]
    )

    assert [event.event_id for event in result.dropped_events] == ["evt_plan"]
    assert {event.event_id for event in result.kept_events} == {
        "evt_action",
        "evt_multi_plan",
        "evt_violation",
    }
    assert result.dropped_task_count == 1
    assert result.kept_task_count == 2
    assert result.category_counts == {
        "action_only_single_agent": 1,
        "action_multi_agent": 1,
        "plan_only": 1,
    }
