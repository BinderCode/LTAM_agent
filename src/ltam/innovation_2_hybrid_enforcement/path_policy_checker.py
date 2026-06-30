"""Path allowlist and blocklist checker for innovation 2.

This module consumes the full PathPolicyIndex produced by innovation 1 and
returns explainable allowlist or blocklist findings for one candidate action.
It does not build the index and does not override static hard rules.
"""

from __future__ import annotations

import hashlib

from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    CandidateAction,
)
from ltam.innovation_1_personal_authorization_graph.path_policy_index import (
    PathPolicyIndex,
    PathPolicyRule,
)
from ltam.innovation_2_hybrid_enforcement.schemas import (
    DecisionAction,
    FindingSeverity,
    PolicyFinding,
)


class PathPolicyChecker:
    """Check whether a candidate action matches path-level policy rules."""

    def __init__(self, index: PathPolicyIndex | None = None) -> None:
        """Create a checker over an optional path policy index."""
        self.index = index
        self._allow = self._rule_map(index.allowlist if index else [])
        self._block = self._rule_map(index.blocklist if index else [])

    def check(self, candidate: CandidateAction) -> list[PolicyFinding]:
        """Return path policy findings for a candidate action."""
        if self.index is None:
            return []
        path_id = self.path_id(candidate)
        findings: list[PolicyFinding] = []
        block_rule = self._block.get(path_id)
        if block_rule is not None:
            findings.append(self._block_finding(block_rule))
        allow_rule = self._allow.get(path_id)
        if allow_rule is not None:
            findings.append(self._allow_finding(allow_rule))
        return findings

    def path_id(self, candidate: CandidateAction) -> str:
        """Return the same stable path id used by PathPolicyIndexBuilder."""
        keys = candidate.expected_edge_keys()
        material = "|".join(keys[edge_type] for edge_type in sorted(keys))
        return hashlib.sha256(material.encode("utf-8")).hexdigest()[:16]

    def _rule_map(self, rules: list[PathPolicyRule]) -> dict[str, PathPolicyRule]:
        """Return rules indexed by path id."""
        return {rule.path_id: rule for rule in rules}

    def _block_finding(self, rule: PathPolicyRule) -> PolicyFinding:
        """Convert a risk blocklist rule into a policy finding."""
        score = 90 if rule.reason == "path_risk_hit" else 80
        return PolicyFinding(
            source="path_policy",
            code="path_blocklist_hit",
            action=DecisionAction.DENY,
            severity=FindingSeverity.HIGH,
            risk_score=score,
            message="candidate action matches a risk path policy rule",
            evidence_refs=tuple(rule.matched_edge_keys),
            metadata=rule.to_dict(),
        )

    def _allow_finding(self, rule: PathPolicyRule) -> PolicyFinding:
        """Convert a normal allowlist rule into a policy finding."""
        return PolicyFinding(
            source="path_policy",
            code="path_allowlist_hit",
            action=DecisionAction.ALLOW,
            severity=FindingSeverity.INFO,
            risk_score=-25,
            message="candidate action matches a stable normal path",
            evidence_refs=tuple(rule.matched_edge_keys),
            metadata=rule.to_dict(),
        )
