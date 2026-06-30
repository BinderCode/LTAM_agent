"""Tests for path policy checker."""

from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    CandidateAction,
)
from ltam.innovation_1_personal_authorization_graph.path_policy_index import (
    PathPolicyIndex,
    PathPolicyRule,
    PathPolicyThresholds,
)
from ltam.innovation_2_hybrid_enforcement.path_policy_checker import PathPolicyChecker


def make_rule(candidate: CandidateAction, list_type: str) -> PathPolicyRule:
    """Create a path policy rule matching a candidate."""
    checker = PathPolicyChecker()
    return PathPolicyRule(
        list_type=list_type,
        path_id=checker.path_id(candidate),
        candidate=candidate,
        reason="path_risk_hit" if list_type == "risk_blocklist" else "stable_normal_path",
        normal_count=10,
        violation_count=0 if list_type != "risk_blocklist" else 8,
        violation_rate=0.0 if list_type != "risk_blocklist" else 0.8,
        normal_support=10,
        violation_support=0 if list_type != "risk_blocklist" else 8,
        path_risk_hit_count=0 if list_type != "risk_blocklist" else 1,
        suggested_risk_level="low" if list_type != "risk_blocklist" else "high",
        matched_edge_keys=["edge_1"],
    )


def test_allowlist_hit_returns_allow_finding() -> None:
    """Checker should return an allow finding for stable normal paths."""
    candidate = CandidateAction("task", "assistant", "read_file", "public_doc", "local")
    index = PathPolicyIndex(PathPolicyThresholds(), allowlist=[make_rule(candidate, "normal_allowlist")])
    findings = PathPolicyChecker(index).check(candidate)
    assert findings[0].code == "path_allowlist_hit"


def test_blocklist_hit_returns_deny_finding() -> None:
    """Checker should return a deny finding for risk paths."""
    candidate = CandidateAction("task", "assistant", "send_external", "secret", "external")
    index = PathPolicyIndex(PathPolicyThresholds(), blocklist=[make_rule(candidate, "risk_blocklist")])
    findings = PathPolicyChecker(index).check(candidate)
    assert findings[0].code == "path_blocklist_hit"
