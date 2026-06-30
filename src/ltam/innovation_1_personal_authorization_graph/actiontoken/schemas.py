"""Token schema definitions.

This module defines framework-neutral data structures for innovation 1:
RootCapability, LLMPlanToken, DelegationToken, ActionToken, and
ExecutionReceipt. The schemas intentionally avoid benchmark-specific fields and
store hashes or abstract labels instead of raw sensitive tool parameters.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, ClassVar, Iterable


WILDCARD = "*"


class TokenValidationError(ValueError):
    """Raised when token issuance or verification fails."""


class ReceiptValidationError(ValueError):
    """Raised when an execution receipt is malformed or unverifiable."""


def _normalize_labels(labels: Iterable[str] | None) -> tuple[str, ...]:
    """Return sorted unique labels, preserving wildcard semantics."""
    if labels is None:
        return (WILDCARD,)
    normalized = tuple(sorted({str(label) for label in labels if str(label)}))
    return normalized or (WILDCARD,)


def _is_subset_or_wildcard(child: tuple[str, ...], parent: tuple[str, ...]) -> bool:
    """Return True when child labels are contained by parent labels."""
    if WILDCARD in parent:
        return True
    if WILDCARD in child:
        return WILDCARD in parent
    return set(child).issubset(parent)


@dataclass(frozen=True)
class Scope:
    """Compact capability scope for delegated and action-level tokens."""

    action_classes: tuple[str, ...] = (WILDCARD,)
    resource_labels: tuple[str, ...] = (WILDCARD,)
    destination_classes: tuple[str, ...] = (WILDCARD,)
    max_depth: int = 4

    def __post_init__(self) -> None:
        """Normalize labels and enforce a non-negative delegation depth."""
        object.__setattr__(self, "action_classes", _normalize_labels(self.action_classes))
        object.__setattr__(self, "resource_labels", _normalize_labels(self.resource_labels))
        object.__setattr__(
            self,
            "destination_classes",
            _normalize_labels(self.destination_classes),
        )
        if self.max_depth < 0:
            raise TokenValidationError("scope max_depth must be non-negative")

    def to_dict(self) -> dict[str, Any]:
        """Convert the scope to a deterministic dictionary."""
        return {
            "action_classes": list(self.action_classes),
            "resource_labels": list(self.resource_labels),
            "destination_classes": list(self.destination_classes),
            "max_depth": self.max_depth,
        }

    def allows_child(self, child: "Scope") -> bool:
        """Return True when this scope can delegate the child scope."""
        if self.max_depth <= 0 or child.max_depth >= self.max_depth:
            return False
        return (
            _is_subset_or_wildcard(child.action_classes, self.action_classes)
            and _is_subset_or_wildcard(child.resource_labels, self.resource_labels)
            and _is_subset_or_wildcard(
                child.destination_classes,
                self.destination_classes,
            )
        )

    def allows_action(
        self,
        action_class: str,
        resource_label: str,
        destination_class: str,
    ) -> bool:
        """Return True when this scope permits one canonical action."""
        action_scope = Scope(
            action_classes=(action_class,),
            resource_labels=(resource_label,),
            destination_classes=(destination_class,),
            max_depth=0,
        )
        return self.allows_child(action_scope)


@dataclass(frozen=True)
class BaseToken:
    """Common signed token fields shared by all token types."""

    token_type: ClassVar[str] = "base"
    token_id: str
    user_id: str
    task_id: str
    agent_id: str
    parent_token_id: str | None
    branch_id: str
    scope: Scope
    issued_at: str
    expires_at: str | None
    nonce: str
    policy_hash: str
    lineage_hash: str
    signature: str = ""

    def extra_payload(self) -> dict[str, Any]:
        """Return subclass-specific fields included in signatures."""
        return {}

    def unsigned_payload(self) -> dict[str, Any]:
        """Return the canonical payload that must be signed."""
        payload = {
            "token_type": self.token_type,
            "token_id": self.token_id,
            "user_id": self.user_id,
            "task_id": self.task_id,
            "agent_id": self.agent_id,
            "parent_token_id": self.parent_token_id,
            "branch_id": self.branch_id,
            "scope": self.scope.to_dict(),
            "issued_at": self.issued_at,
            "expires_at": self.expires_at,
            "nonce": self.nonce,
            "policy_hash": self.policy_hash,
            "lineage_hash": self.lineage_hash,
        }
        payload.update(self.extra_payload())
        return payload

    def to_dict(self) -> dict[str, Any]:
        """Return the signed token as a dictionary."""
        payload = self.unsigned_payload()
        payload["signature"] = self.signature
        return payload

    def with_signature(self, signature: str) -> "BaseToken":
        """Return a copy of this token with a signature attached."""
        return replace(self, signature=signature)


@dataclass(frozen=True)
class RootCapability(BaseToken):
    """Root capability issued by LTAM for one user task."""

    token_type: ClassVar[str] = "root_capability"


@dataclass(frozen=True)
class LLMPlanToken(BaseToken):
    """Token binding an LLM-produced plan hash to a task lineage."""

    token_type: ClassVar[str] = "llm_plan_token"
    plan_hash: str = ""

    def extra_payload(self) -> dict[str, Any]:
        """Return LLM plan fields included in signatures."""
        return {"plan_hash": self.plan_hash}


@dataclass(frozen=True)
class DelegationToken(BaseToken):
    """Token representing an agent-agent delegation edge."""

    token_type: ClassVar[str] = "delegation_token"
    delegated_from_agent_id: str = ""
    delegated_to_agent_id: str = ""
    delegation_reason_hash: str = ""

    def extra_payload(self) -> dict[str, Any]:
        """Return delegation fields included in signatures."""
        return {
            "delegated_from_agent_id": self.delegated_from_agent_id,
            "delegated_to_agent_id": self.delegated_to_agent_id,
            "delegation_reason_hash": self.delegation_reason_hash,
        }


@dataclass(frozen=True)
class ActionToken(BaseToken):
    """Token authorizing one canonical side-effect action."""

    token_type: ClassVar[str] = "action_token"
    action_class: str = ""
    resource_selector: str = ""
    resource_label: str = ""
    destination_class: str = ""
    params_hash: str = ""
    canonical_action_hash: str = ""

    def extra_payload(self) -> dict[str, Any]:
        """Return action fields included in signatures."""
        return {
            "action_class": self.action_class,
            "resource_selector": self.resource_selector,
            "resource_label": self.resource_label,
            "destination_class": self.destination_class,
            "params_hash": self.params_hash,
            "canonical_action_hash": self.canonical_action_hash,
        }


@dataclass(frozen=True)
class ExecutionReceipt:
    """Signed proof that LTAM made a decision for one ActionToken."""

    receipt_id: str
    action_token_id: str
    user_id: str
    task_id: str
    agent_id: str
    branch_id: str
    canonical_action_hash: str
    decision: str
    result_hash: str
    issued_at: str
    lineage_hash: str
    signature: str = ""

    def unsigned_payload(self) -> dict[str, Any]:
        """Return the canonical receipt payload that must be signed."""
        return {
            "receipt_id": self.receipt_id,
            "action_token_id": self.action_token_id,
            "user_id": self.user_id,
            "task_id": self.task_id,
            "agent_id": self.agent_id,
            "branch_id": self.branch_id,
            "canonical_action_hash": self.canonical_action_hash,
            "decision": self.decision,
            "result_hash": self.result_hash,
            "issued_at": self.issued_at,
            "lineage_hash": self.lineage_hash,
        }

    def to_dict(self) -> dict[str, Any]:
        """Return the signed receipt as a dictionary."""
        payload = self.unsigned_payload()
        payload["signature"] = self.signature
        return payload

    def with_signature(self, signature: str) -> "ExecutionReceipt":
        """Return a copy of this receipt with a signature attached."""
        return replace(self, signature=signature)
