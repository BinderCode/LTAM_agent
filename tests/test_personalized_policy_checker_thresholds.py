"""Tests for personalized hard-deny versus confirm thresholds."""

from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    AuthorizationPathProfile,
    CandidateAction,
    ProfileEdge,
)
from ltam.innovation_1_personal_authorization_graph.user_preference_schema import (
    UserPreferenceSnapshot,
)
from ltam.innovation_2_hybrid_enforcement.personalized_policy_checker import (
    PersonalizedPolicyChecker,
)
from ltam.innovation_2_hybrid_enforcement.schemas import DecisionAction


def _profile(candidate: CandidateAction, risk_level: str = "low"):
    """Return a fully matched profile with canonical edge keys."""
    keys = candidate.expected_edge_keys()
    return AuthorizationPathProfile(
        candidate=candidate,
        edges=[
            ProfileEdge("task_agent", keys["task_agent"], "task", "agent", True, 10, 0),
            ProfileEdge("agent_action", keys["agent_action"], "agent", "action", True, 10, 0),
            ProfileEdge("action_resource", keys["action_resource"], "action", "resource", True, 10, 0),
            ProfileEdge("resource_destination", keys["resource_destination"], "resource", "destination", True, 10, 0),
        ],
        suggested_risk_level=risk_level,
    )


def test_deny_only_personal_feedback_requires_confirmation() -> None:
    """Verify deny-only user feedback does not become a hard block by itself."""
    candidate = CandidateAction("task", "reader", "read_file", "public_doc", "local")
    snapshot = UserPreferenceSnapshot("user_a")
    edge_key = candidate.expected_edge_keys()["agent_action"]
    snapshot.get_or_create(edge_key).observe("deny", "fb_deny", "ts")

    findings = PersonalizedPolicyChecker().check(_profile(candidate), snapshot)

    assert len(findings) == 1
    assert findings[0].code == "personalized_low_trust_path"
    assert findings[0].action == DecisionAction.REQUIRE_CONFIRM


def test_incident_feedback_still_hard_denies() -> None:
    """Verify incident feedback remains strong enough for hard denial."""
    candidate = CandidateAction("task", "reader", "read_file", "public_doc", "local")
    snapshot = UserPreferenceSnapshot("user_a")
    edge_key = candidate.expected_edge_keys()["agent_action"]
    snapshot.get_or_create(edge_key).observe("incident", "fb_bad", "ts")

    findings = PersonalizedPolicyChecker().check(_profile(candidate), snapshot)

    assert len(findings) == 1
    assert findings[0].code == "personalized_risky_path"
    assert findings[0].action == DecisionAction.DENY
