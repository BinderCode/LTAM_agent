"""Tests for authorization-profile drift detection."""

from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    AuthorizationPathProfile,
    CandidateAction,
    ProfileEdge,
)
from ltam.innovation_2_hybrid_enforcement.drift_detector import DriftDetector


def test_missing_edge_triggers_confirmation() -> None:
    """Missing graph edges should require confirmation."""
    candidate = CandidateAction("task", "assistant", "write_file", "public_doc", "local")
    profile = AuthorizationPathProfile(
        candidate=candidate,
        edges=[
            ProfileEdge("task_agent", "e1", "task", "assistant", True, 5, 0),
            ProfileEdge("agent_action", "e2", "assistant", "write_file", False),
        ],
    )
    findings = DriftDetector().detect(profile)
    assert any(item.code == "missing_authorization_path_edges" for item in findings)


def test_path_risk_triggers_deny() -> None:
    """Path-risk profile hits should produce high-risk finding."""
    candidate = CandidateAction("task", "assistant", "send_external", "secret", "external")
    risk_edge = ProfileEdge(
        "path_risk",
        "risk_edge",
        "path",
        "risk_event",
        True,
        violation_count=2,
        evidence_refs=["ev1"],
    )
    profile = AuthorizationPathProfile(candidate=candidate, edges=[], path_risk_hits=[risk_edge])
    findings = DriftDetector().detect(profile)
    assert any(item.code == "authorization_profile_path_risk" for item in findings)
