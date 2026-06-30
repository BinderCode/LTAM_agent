"""Tests for user preference overlay schemas."""

import pytest

from ltam.innovation_1_personal_authorization_graph.user_preference_schema import (
    UserEdgePreference,
    UserPreferenceError,
    UserPreferenceSnapshot,
)


def test_user_edge_preference_updates_counts_and_trust() -> None:
    """Verify feedback signals update counts and trust score direction."""
    preference = UserEdgePreference(user_id="user_a", edge_key="edge_1")

    preference.observe("confirm", "evt_1", "2026-06-12T00:00:00Z")
    first_trust = preference.trust_score
    preference.observe("confirm", "evt_2", "2026-06-12T00:01:00Z")
    preference.observe("deny", "evt_3", "2026-06-12T00:02:00Z")

    assert preference.confirm_count == 2
    assert preference.deny_count == 1
    assert preference.total_feedback_count == 3
    assert preference.trust_score < first_trust
    assert preference.evidence_refs == ["evt_1", "evt_2", "evt_3"]


def test_user_preference_rejects_unknown_signal() -> None:
    """Verify invalid preference signals raise a clear error."""
    preference = UserEdgePreference(user_id="user_a", edge_key="edge_1")

    with pytest.raises(UserPreferenceError):
        preference.observe("maybe", "evt_1", "2026-06-12T00:00:00Z")


def test_user_preference_snapshot_round_trips() -> None:
    """Verify a user preference snapshot round-trips through dictionaries."""
    snapshot = UserPreferenceSnapshot(user_id="user_a")
    snapshot.get_or_create("edge_1").observe("confirm", "evt_1", "ts")
    snapshot.get_or_create("edge_2").observe("incident", "evt_2", "ts")

    loaded = UserPreferenceSnapshot.from_dict(snapshot.to_dict())

    assert loaded.user_id == "user_a"
    assert loaded.edge_count == 2
    assert loaded.preferences["edge_1"].confirm_count == 1
    assert loaded.preferences["edge_2"].preference_state == "risky"
