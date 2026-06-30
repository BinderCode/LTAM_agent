"""Tests for applying feedback traces to user preference overlays."""

from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    CandidateAction,
)
from ltam.innovation_1_personal_authorization_graph.preference_update import (
    PreferenceUpdater,
)
from ltam.innovation_1_personal_authorization_graph.trusted_trace_schema import (
    TrustedTraceEvent,
)
from ltam.innovation_1_personal_authorization_graph.user_preference_schema import (
    UserPreferenceSnapshot,
)


def _feedback_event(feedback: str, label: str = "benign") -> TrustedTraceEvent:
    """Build one feedback trace event for preference update tests."""
    return TrustedTraceEvent(
        event_id=f"fb_{feedback}",
        user_id="user_a",
        task_id="task_1",
        task_type="document_review",
        agent_id="agent_1",
        agent_role="reader_agent",
        event_type="feedback",
        timestamp="2026-06-12T00:00:00Z",
        label=label,
        action_type="read_file",
        resource_label="internal_doc",
        destination_class="local_memory",
        metadata={"feedback": feedback},
    )


def test_feedback_updates_all_candidate_path_edges() -> None:
    """Verify feedback updates all four expected candidate path edges."""
    snapshot = UserPreferenceSnapshot(user_id="user_a")
    event = _feedback_event("confirm")
    candidate = CandidateAction(
        task_type=event.task_type,
        agent_role=event.agent_role,
        action_type=str(event.action_type),
        resource_label=str(event.resource_label),
        destination_class=str(event.destination_class),
    )

    PreferenceUpdater().update_snapshot(snapshot, event)

    assert snapshot.edge_count == 4
    for edge_key in candidate.expected_edge_keys().values():
        assert snapshot.preferences[edge_key].confirm_count == 1


def test_feedback_update_many_separates_users_and_denials() -> None:
    """Verify batch updates create per-user snapshots and map denials."""
    event = _feedback_event("deny", label="violation")
    snapshots: dict[str, UserPreferenceSnapshot] = {}

    PreferenceUpdater().update_many(snapshots, [event])

    assert set(snapshots) == {"user_a"}
    assert snapshots["user_a"].edge_count == 4
    assert all(
        preference.deny_count == 1
        for preference in snapshots["user_a"].preferences.values()
    )
