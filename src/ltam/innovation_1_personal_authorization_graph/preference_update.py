"""Update user preference overlays from trusted feedback traces.

This module belongs to innovation 1. It consumes LTAM feedback trace events and
updates per-user edge preferences for the expected candidate-action path. It
does not alter the global authorization graph or make allow/deny decisions.
"""

from __future__ import annotations

from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    CandidateAction,
)
from ltam.innovation_1_personal_authorization_graph.trusted_trace_schema import (
    TrustedTraceEvent,
)
from ltam.innovation_1_personal_authorization_graph.user_preference_schema import (
    UserPreferenceSnapshot,
)


CONFIRM_FEEDBACK = {"confirm", "confirmed", "allow", "allowed", "approve", "approved"}
DENY_FEEDBACK = {"reject", "rejected", "deny", "denied", "block", "blocked"}
REVOKE_FEEDBACK = {"revoke", "revoked", "rollback", "rolled_back"}
INCIDENT_FEEDBACK = {"incident", "problem", "harmful", "unsafe", "abuse"}


class PreferenceUpdateError(ValueError):
    """Raised when a feedback trace cannot be converted into a preference."""


class PreferenceUpdater:
    """Apply feedback traces to per-user preference snapshots."""

    def update_many(
        self,
        snapshots: dict[str, UserPreferenceSnapshot],
        events: list[TrustedTraceEvent],
    ) -> dict[str, UserPreferenceSnapshot]:
        """Update snapshots with every feedback event and return the map."""
        for event in events:
            if event.event_type != "feedback":
                continue
            snapshot = snapshots.setdefault(
                event.user_id,
                UserPreferenceSnapshot(user_id=event.user_id),
            )
            self.update_snapshot(snapshot, event)
        return snapshots

    def update_snapshot(
        self,
        snapshot: UserPreferenceSnapshot,
        event: TrustedTraceEvent,
    ) -> UserPreferenceSnapshot:
        """Update one user snapshot from one feedback trace event."""
        if event.event_type != "feedback":
            return snapshot
        if snapshot.user_id != event.user_id:
            raise PreferenceUpdateError("snapshot.user_id does not match event.user_id")
        candidate = self._candidate_from_event(event)
        signal = self._signal_from_event(event)
        for edge_key in candidate.expected_edge_keys().values():
            snapshot.get_or_create(edge_key).observe(signal, event.event_id, event.timestamp)
        return snapshot

    def _candidate_from_event(self, event: TrustedTraceEvent) -> CandidateAction:
        """Build a candidate action path from a feedback trace event."""
        missing = [
            field_name
            for field_name, value in (
                ("action_type", event.action_type),
                ("resource_label", event.resource_label),
                ("destination_class", event.destination_class),
            )
            if value is None or str(value).strip() == ""
        ]
        if missing:
            raise PreferenceUpdateError(f"feedback event missing fields: {missing}")
        return CandidateAction(
            task_type=event.task_type,
            agent_role=event.agent_role,
            action_type=str(event.action_type),
            resource_label=str(event.resource_label),
            destination_class=str(event.destination_class),
        )

    def _signal_from_event(self, event: TrustedTraceEvent) -> str:
        """Return a normalized preference signal from trace metadata and label."""
        raw_feedback = str(event.metadata.get("feedback", "")).strip().lower()
        if raw_feedback in CONFIRM_FEEDBACK:
            return "confirm"
        if raw_feedback in DENY_FEEDBACK:
            return "deny"
        if raw_feedback in REVOKE_FEEDBACK:
            return "revoke"
        if raw_feedback in INCIDENT_FEEDBACK:
            return "incident"
        if event.label == "benign":
            return "confirm"
        if event.label == "violation":
            return "deny"
        return "incident"
