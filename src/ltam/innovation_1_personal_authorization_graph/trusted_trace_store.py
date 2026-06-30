"""Trusted trace table storage.

This module appends, reads, and queries trusted trace events. In the current
simulation it uses local JSONL files; after SGX migration the storage backend
can be replaced while preserving the same trace-table interface.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from ltam.innovation_1_personal_authorization_graph.trusted_trace_schema import (
    TrustedTraceEvent,
)


class TrustedTraceStore:
    """Append-only JSONL store for trusted trace events."""

    def __init__(self, path: str | Path) -> None:
        """Create a trace store at a JSONL path."""
        self.path = Path(path)

    def append(self, event: TrustedTraceEvent) -> None:
        """Append one trusted trace event to the JSONL store."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event.to_dict(), sort_keys=True) + "\n")

    def extend(self, events: Iterable[TrustedTraceEvent]) -> None:
        """Append multiple trusted trace events in order."""
        for event in events:
            self.append(event)

    def read_all(self) -> list[TrustedTraceEvent]:
        """Read all trusted trace events from the store."""
        if not self.path.exists():
            return []
        events: list[TrustedTraceEvent] = []
        with self.path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    events.append(TrustedTraceEvent.from_dict(json.loads(line)))
        return events

    def get_by_event_id(self, event_id: str) -> TrustedTraceEvent | None:
        """Return one event by id, or None when absent."""
        for event in self.read_all():
            if event.event_id == event_id:
                return event
        return None

    def query(
        self,
        event_type: str | None = None,
        label: str | None = None,
        agent_role: str | None = None,
    ) -> list[TrustedTraceEvent]:
        """Return events matching optional type, label, and agent role filters."""
        events = self.read_all()
        if event_type is not None:
            events = [event for event in events if event.event_type == event_type]
        if label is not None:
            events = [event for event in events if event.label == label]
        if agent_role is not None:
            events = [event for event in events if event.agent_role == agent_role]
        return events
