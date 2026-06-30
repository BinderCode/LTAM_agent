"""Trusted trace table schemas.

This module defines the static trace-table records for innovation 1. The trace
table keeps concrete per-event evidence such as token ids, receipt ids, lineage
hashes, signatures, timestamps, params hashes, and resource selector hashes.
These fields are intentionally kept outside graph node keys so the Personal
Authorization Graph can merge stable semantic behavior.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


ALLOWED_EVENT_TYPES = {
    "llm_plan",
    "delegation",
    "action",
    "receipt",
    "feedback",
    "violation",
}
ALLOWED_LABELS = {"benign", "risky", "violation", "unknown"}


class TraceValidationError(ValueError):
    """Raised when a trusted trace event is malformed."""


@dataclass(frozen=True)
class TrustedTraceEvent:
    """Concrete trusted evidence for one LTAM-observed runtime event."""

    event_id: str
    user_id: str
    task_id: str
    task_type: str
    agent_id: str
    agent_role: str
    event_type: str
    timestamp: str
    label: str = "benign"
    parent_event_id: str | None = None
    parent_token_id: str | None = None
    token_id: str | None = None
    receipt_id: str | None = None
    branch_id: str | None = None
    target_agent_id: str | None = None
    target_agent_role: str | None = None
    action_type: str | None = None
    resource_label: str | None = None
    resource_selector_hash: str | None = None
    destination_class: str | None = None
    params_hash: str | None = None
    scope: dict[str, Any] = field(default_factory=dict)
    decision: str | None = None
    result_hash: str | None = None
    lineage_hash: str | None = None
    policy_hash: str | None = None
    signature: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Validate required fields and event-specific minimum fields."""
        self._require_non_empty("event_id", self.event_id)
        self._require_non_empty("user_id", self.user_id)
        self._require_non_empty("task_id", self.task_id)
        self._require_non_empty("task_type", self.task_type)
        self._require_non_empty("agent_id", self.agent_id)
        self._require_non_empty("agent_role", self.agent_role)
        self._require_non_empty("timestamp", self.timestamp)
        if self.event_type not in ALLOWED_EVENT_TYPES:
            raise TraceValidationError(f"unsupported event_type: {self.event_type}")
        if self.label not in ALLOWED_LABELS:
            raise TraceValidationError(f"unsupported label: {self.label}")
        if self.event_type == "delegation":
            self._require_non_empty("target_agent_role", self.target_agent_role)
        if self.event_type in {"action", "violation"}:
            self._require_non_empty("action_type", self.action_type)
            self._require_non_empty("resource_label", self.resource_label)
            self._require_non_empty("destination_class", self.destination_class)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable trace event dictionary."""
        return {
            "event_id": self.event_id,
            "user_id": self.user_id,
            "task_id": self.task_id,
            "task_type": self.task_type,
            "agent_id": self.agent_id,
            "agent_role": self.agent_role,
            "event_type": self.event_type,
            "timestamp": self.timestamp,
            "label": self.label,
            "parent_event_id": self.parent_event_id,
            "parent_token_id": self.parent_token_id,
            "token_id": self.token_id,
            "receipt_id": self.receipt_id,
            "branch_id": self.branch_id,
            "target_agent_id": self.target_agent_id,
            "target_agent_role": self.target_agent_role,
            "action_type": self.action_type,
            "resource_label": self.resource_label,
            "resource_selector_hash": self.resource_selector_hash,
            "destination_class": self.destination_class,
            "params_hash": self.params_hash,
            "scope": self.scope,
            "decision": self.decision,
            "result_hash": self.result_hash,
            "lineage_hash": self.lineage_hash,
            "policy_hash": self.policy_hash,
            "signature": self.signature,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TrustedTraceEvent":
        """Build a trace event from a JSON-decoded dictionary."""
        return cls(**data)

    def _require_non_empty(self, field_name: str, value: str | None) -> None:
        """Raise when a required string field is absent or blank."""
        if value is None or str(value).strip() == "":
            raise TraceValidationError(f"{field_name} is required")
