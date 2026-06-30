"""JSON persistence for user preference overlays.

This module belongs to innovation 1. It saves and loads per-user preference
snapshots that reference global authorization graph edge keys. It does not
store graph topology, sealed storage metadata, or enforcement decisions.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ltam.innovation_1_personal_authorization_graph.user_preference_schema import (
    UserPreferenceSnapshot,
)


USER_PREFERENCE_SCHEMA_VERSION = 1


class UserPreferenceStoreError(ValueError):
    """Raised when a user preference store file is malformed."""


class UserPreferenceStore:
    """Save and load user preference snapshots as one JSON file."""

    def __init__(self, store_path: str | Path) -> None:
        """Create a store bound to one JSON file."""
        self.store_path = Path(store_path)

    def save_snapshots(self, snapshots: dict[str, UserPreferenceSnapshot]) -> Path:
        """Persist all user preference snapshots and return the output path."""
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema_version": USER_PREFERENCE_SCHEMA_VERSION,
            "users": {
                user_id: snapshot.to_dict()
                for user_id, snapshot in sorted(snapshots.items())
            },
        }
        with self.store_path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
        return self.store_path

    def load_snapshots(self) -> dict[str, UserPreferenceSnapshot]:
        """Load all user preference snapshots from disk."""
        payload = self._read_payload()
        version = payload.get("schema_version")
        if version != USER_PREFERENCE_SCHEMA_VERSION:
            raise UserPreferenceStoreError(f"unsupported schema_version: {version}")
        users = payload.get("users")
        if not isinstance(users, dict):
            raise UserPreferenceStoreError("users must be an object")
        return {
            user_id: UserPreferenceSnapshot.from_dict(snapshot)
            for user_id, snapshot in users.items()
        }

    def load_user(self, user_id: str) -> UserPreferenceSnapshot:
        """Load one user snapshot or return an empty snapshot if absent."""
        snapshots = self.load_snapshots() if self.exists() else {}
        return snapshots.get(user_id, UserPreferenceSnapshot(user_id=user_id))

    def exists(self) -> bool:
        """Return whether this preference store exists."""
        return self.store_path.exists()

    def _read_payload(self) -> dict[str, Any]:
        """Read and validate the top-level JSON payload."""
        if not self.store_path.exists():
            raise UserPreferenceStoreError(f"preference store not found: {self.store_path}")
        with self.store_path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        if not isinstance(payload, dict):
            raise UserPreferenceStoreError("preference store must contain an object")
        return payload
