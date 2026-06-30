"""Tests for innovation-2 policy configuration."""

from ltam.innovation_2_hybrid_enforcement.policy_config import StaticPolicyConfig


def test_policy_config_serializes_core_sets() -> None:
    """StaticPolicyConfig should expose JSON-friendly policy sets."""
    config = StaticPolicyConfig()
    data = config.to_dict()
    assert "execute_shell" in data["high_risk_actions"]
    assert "sensitive_data" in data["sensitive_resources"]
    assert data["thresholds"]["deny_score"] == 80
