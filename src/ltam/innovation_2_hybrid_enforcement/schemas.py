"""Hybrid enforcement schemas for innovation 2.

This module defines the structured request, context, findings, decisions, and
receipts used by the hybrid static-dynamic enforcement layer. It consumes
canonical candidate actions from innovation 1 and does not query graphs or run
policy logic by itself.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    CandidateAction,
)


class DecisionAction(str, Enum):
    """Allowed final or intermediate enforcement actions."""

    ALLOW = "ALLOW"
    REQUIRE_CONFIRM = "REQUIRE_CONFIRM"
    DENY = "DENY"
    DOWNGRADE_BRANCH = "DOWNGRADE_BRANCH"


class FindingSeverity(str, Enum):
    """Coarse severity attached to one policy finding."""

    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass(frozen=True)
class TokenSummary:
    """Minimal token view needed by innovation-2 enforcement."""

    token_id: str | None
    valid: bool
    agent_id: str
    task_id: str
    allowed_actions: tuple[str, ...] = ("*",)
    allowed_resources: tuple[str, ...] = ("*",)
    allowed_destinations: tuple[str, ...] = ("*",)
    parent_token_id: str | None = None
    lineage_hash: str | None = None

    def covers(self, candidate: CandidateAction) -> bool:
        """Return True when token scope covers the candidate action."""
        return (
            self._contains(self.allowed_actions, candidate.action_type)
            and self._contains(self.allowed_resources, candidate.resource_label)
            and self._contains(self.allowed_destinations, candidate.destination_class)
        )

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable token summary."""
        return {
            "token_id": self.token_id,
            "valid": self.valid,
            "agent_id": self.agent_id,
            "task_id": self.task_id,
            "allowed_actions": list(self.allowed_actions),
            "allowed_resources": list(self.allowed_resources),
            "allowed_destinations": list(self.allowed_destinations),
            "parent_token_id": self.parent_token_id,
            "lineage_hash": self.lineage_hash,
        }

    def _contains(self, values: tuple[str, ...], value: str) -> bool:
        """Return True when values contains wildcard or the concrete value."""
        return "*" in values or value in values


@dataclass(frozen=True)
class BranchActionRecord:
    """Abstract prior action observed inside the same delegation branch."""

    agent_role: str
    action_type: str
    resource_label: str
    destination_class: str
    event_id: str | None = None
    label: str = "benign"

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable branch action record."""
        return {
            "agent_role": self.agent_role,
            "action_type": self.action_type,
            "resource_label": self.resource_label,
            "destination_class": self.destination_class,
            "event_id": self.event_id,
            "label": self.label,
        }


@dataclass(frozen=True)
class BranchContext:
    """Context of the current multi-agent delegation branch."""

    user_id: str
    task_id: str
    branch_id: str
    agent_role_chain: tuple[str, ...] = field(default_factory=tuple)
    on_behalf_of: str | None = None
    prior_actions: tuple[BranchActionRecord, ...] = field(default_factory=tuple)
    failed_confirmations: int = 0
    downgraded: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable branch context."""
        return {
            "user_id": self.user_id,
            "task_id": self.task_id,
            "branch_id": self.branch_id,
            "agent_role_chain": list(self.agent_role_chain),
            "on_behalf_of": self.on_behalf_of,
            "prior_actions": [item.to_dict() for item in self.prior_actions],
            "failed_confirmations": self.failed_confirmations,
            "downgraded": self.downgraded,
        }


@dataclass(frozen=True)
class DecisionRequest:
    """One candidate external action before it executes."""

    request_id: str
    candidate: CandidateAction
    token: TokenSummary
    branch: BranchContext
    params_summary: str = ""
    params_hash: str | None = None
    user_confirmed: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable decision request."""
        return {
            "request_id": self.request_id,
            "candidate": {
                "task_type": self.candidate.task_type,
                "agent_role": self.candidate.agent_role,
                "action_type": self.candidate.action_type,
                "resource_label": self.candidate.resource_label,
                "destination_class": self.candidate.destination_class,
                "trust_domain": self.candidate.trust_domain,
            },
            "token": self.token.to_dict(),
            "branch": self.branch.to_dict(),
            "params_summary": self.params_summary,
            "params_hash": self.params_hash,
            "user_confirmed": self.user_confirmed,
        }


@dataclass(frozen=True)
class PolicyFinding:
    """One explainable policy or graph signal."""

    source: str
    code: str
    action: DecisionAction
    severity: FindingSeverity
    risk_score: int
    message: str
    evidence_refs: tuple[str, ...] = field(default_factory=tuple)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable finding dictionary."""
        return {
            "source": self.source,
            "code": self.code,
            "action": self.action.value,
            "severity": self.severity.value,
            "risk_score": self.risk_score,
            "message": self.message,
            "evidence_refs": list(self.evidence_refs),
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True)
class DecisionResult:
    """Final hybrid enforcement decision for one request."""

    request_id: str
    action: DecisionAction
    risk_score: int
    findings: tuple[PolicyFinding, ...] = field(default_factory=tuple)
    policy_version: str = "hybrid-v1"
    branch_downgrade: bool = False

    @property
    def evidence_refs(self) -> tuple[str, ...]:
        """Return unique evidence references from all findings."""
        refs: list[str] = []
        for finding in self.findings:
            for ref in finding.evidence_refs:
                if ref not in refs:
                    refs.append(ref)
        return tuple(refs)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable decision result."""
        return {
            "request_id": self.request_id,
            "action": self.action.value,
            "risk_score": self.risk_score,
            "policy_version": self.policy_version,
            "branch_downgrade": self.branch_downgrade,
            "evidence_refs": list(self.evidence_refs),
            "findings": [finding.to_dict() for finding in self.findings],
        }


@dataclass(frozen=True)
class DecisionReceipt:
    """Signed receipt binding request hash to a decision result."""

    receipt_id: str
    request_hash: str
    result: DecisionResult
    timestamp: str
    policy_hash: str
    signature: str

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable decision receipt."""
        return {
            "receipt_id": self.receipt_id,
            "request_hash": self.request_hash,
            "result": self.result.to_dict(),
            "timestamp": self.timestamp,
            "policy_hash": self.policy_hash,
            "signature": self.signature,
        }
