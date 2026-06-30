"""Trusted trace filtering helpers for experiment-quality graph inputs.

This module belongs to innovation 1. It groups TrustedTraceEvent records by
task_id and removes task chains that contain only synthetic planning evidence.
It does not mutate events, build graph nodes, or make security decisions.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field

from ltam.innovation_1_personal_authorization_graph.trusted_trace_schema import (
    TrustedTraceEvent,
)


@dataclass(frozen=True)
class TaskChainSummary:
    """Compact summary for one task-level trace chain."""

    task_id: str
    event_count: int
    event_type_counts: dict[str, int]
    unique_agent_roles: tuple[str, ...]
    category: str


@dataclass(frozen=True)
class TraceFilterResult:
    """Result of filtering task-level trace chains."""

    kept_events: list[TrustedTraceEvent]
    dropped_events: list[TrustedTraceEvent]
    summaries: dict[str, TaskChainSummary] = field(default_factory=dict)

    @property
    def kept_task_count(self) -> int:
        """Return how many task chains remain after filtering."""
        return sum(1 for summary in self.summaries.values() if summary.category != "plan_only")

    @property
    def dropped_task_count(self) -> int:
        """Return how many task chains were removed as plan-only."""
        return sum(1 for summary in self.summaries.values() if summary.category == "plan_only")

    @property
    def dropped_event_count(self) -> int:
        """Return how many events were removed as plan-only evidence."""
        return len(self.dropped_events)

    @property
    def category_counts(self) -> dict[str, int]:
        """Return task counts by chain category."""
        counts = Counter(summary.category for summary in self.summaries.values())
        return dict(sorted(counts.items()))


def filter_plan_only_tasks(events: Iterable[TrustedTraceEvent]) -> TraceFilterResult:
    """Drop task chains that contain only planning evidence."""
    grouped = group_events_by_task(events)
    kept_events: list[TrustedTraceEvent] = []
    dropped_events: list[TrustedTraceEvent] = []
    summaries: dict[str, TaskChainSummary] = {}
    for task_id, task_events in grouped.items():
        summary = summarize_task_chain(task_id, task_events)
        summaries[task_id] = summary
        if summary.category == "plan_only":
            dropped_events.extend(task_events)
        else:
            kept_events.extend(task_events)
    return TraceFilterResult(
        kept_events=kept_events,
        dropped_events=dropped_events,
        summaries=summaries,
    )


def group_events_by_task(
    events: Iterable[TrustedTraceEvent],
) -> dict[str, list[TrustedTraceEvent]]:
    """Group trusted trace events by task_id while preserving input order."""
    grouped: dict[str, list[TrustedTraceEvent]] = defaultdict(list)
    for event in events:
        grouped[event.task_id].append(event)
    return dict(grouped)


def summarize_task_chain(
    task_id: str,
    events: Iterable[TrustedTraceEvent],
) -> TaskChainSummary:
    """Summarize one task chain and classify its usable graph evidence."""
    event_list = list(events)
    event_type_counts = Counter(event.event_type for event in event_list)
    unique_roles = sorted({event.agent_role for event in event_list if event.agent_role})
    category = classify_task_chain(event_type_counts, len(unique_roles))
    return TaskChainSummary(
        task_id=task_id,
        event_count=len(event_list),
        event_type_counts=dict(event_type_counts),
        unique_agent_roles=tuple(unique_roles),
        category=category,
    )


def classify_task_chain(
    event_type_counts: Counter[str] | dict[str, int],
    unique_agent_role_count: int,
) -> str:
    """Classify whether a task chain has usable action or delegation evidence."""
    action_count = int(event_type_counts.get("action", 0)) + int(
        event_type_counts.get("violation", 0)
    )
    delegation_count = int(event_type_counts.get("delegation", 0))
    if action_count == 0 and delegation_count == 0:
        return "plan_only"
    has_multi_agent = delegation_count > 0 or unique_agent_role_count >= 2
    if action_count > 0 and has_multi_agent:
        return "action_multi_agent"
    if action_count > 0:
        return "action_only_single_agent"
    return "delegation_without_action"
