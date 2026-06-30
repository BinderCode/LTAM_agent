"""Tests for JSON persistence of user preference overlays."""

import json

import pytest

from ltam.innovation_1_personal_authorization_graph.user_preference_schema import (
    UserPreferenceSnapshot,
)
from ltam.innovation_1_personal_authorization_graph.user_preference_store import (
    UserPreferenceStore,
    UserPreferenceStoreError,
)


def test_user_preference_store_round_trips(tmp_path) -> None:
    """Verify preference snapshots save and load through JSON."""
    snapshot = UserPreferenceSnapshot(user_id="user_a")
    snapshot.get_or_create("edge_1").observe("confirm", "evt_1", "ts")
    store = UserPreferenceStore(tmp_path / "preferences.json")

    path = store.save_snapshots({"user_a": snapshot})
    loaded = store.load_snapshots()

    assert path.exists()
    assert store.exists()
    assert loaded["user_a"].preferences["edge_1"].confirm_count == 1
    assert store.load_user("missing").edge_count == 0


def test_user_preference_store_rejects_bad_version(tmp_path) -> None:
    """Verify malformed schema versions are rejected."""
    path = tmp_path / "preferences.json"
    with path.open("w", encoding="utf-8") as handle:
        json.dump({"schema_version": 999, "users": {}}, handle)

    with pytest.raises(UserPreferenceStoreError):
        UserPreferenceStore(path).load_snapshots()
