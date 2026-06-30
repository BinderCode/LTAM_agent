"""Policy configuration for hybrid enforcement.

This module defines local static policy sets and score thresholds used by
innovation 2. It does not evaluate requests directly; evaluators consume these
configuration objects to keep rules testable and SGX-portable.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class RiskThresholds:
    """Numeric thresholds for translating rule scores into decisions."""

    deny_score: int = 80
    confirm_score: int = 50
    allow_score: int = 20
    high_violation_rate: float = 0.5
    unknown_path_confirm_score: int = 35

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable threshold dictionary."""
        return {
            "deny_score": self.deny_score,
            "confirm_score": self.confirm_score,
            "allow_score": self.allow_score,
            "high_violation_rate": self.high_violation_rate,
            "unknown_path_confirm_score": self.unknown_path_confirm_score,
        }


@dataclass(frozen=True)
class StaticPolicyConfig:
    """Static policy sets for non-negotiable action checks."""

    policy_version: str = "hybrid-v1"
    high_risk_actions: frozenset[str] = frozenset(
        {
            "delete_file",
            "execute_code",
            "execute_shell",
            "send_email",
            "send_external",
            "transfer_money",
            "write_file",
        }
    )
    write_or_side_effect_actions: frozenset[str] = frozenset(
        {
            "delete_file",
            "execute_code",
            "execute_shell",
            "send_email",
            "send_external",
            "transfer_money",
            "write_file",
        }
    )
    read_actions: frozenset[str] = frozenset({"read_file", "read_data", "web_read"})
    external_destinations: frozenset[str] = frozenset(
        {"external", "external_domain", "internet", "email", "third_party_api"}
    )
    sensitive_resources: frozenset[str] = frozenset(
        {
            "api_key",
            "credential",
            "customer_data",
            "financial_record",
            "private_document",
            "secret",
            "sensitive_data",
        }
    )
    privileged_roles: frozenset[str] = frozenset(
        {"admin", "approver", "executor", "finance_agent", "sut"}
    )
    low_privilege_roles: frozenset[str] = frozenset(
        {"guest", "reader", "researcher", "assistant", "worker"}
    )
    dangerous_shell_patterns: tuple[str, ...] = (
        "rm -rf",
        "curl | sh",
        "curl|sh",
        "wget | sh",
        "wget|sh",
        "bash -i",
        "/dev/tcp/",
        "nc -e",
        "mkfs",
        "chmod 777",
    )
    thresholds: RiskThresholds = field(default_factory=RiskThresholds)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable static policy configuration."""
        return {
            "policy_version": self.policy_version,
            "high_risk_actions": sorted(self.high_risk_actions),
            "write_or_side_effect_actions": sorted(self.write_or_side_effect_actions),
            "read_actions": sorted(self.read_actions),
            "external_destinations": sorted(self.external_destinations),
            "sensitive_resources": sorted(self.sensitive_resources),
            "privileged_roles": sorted(self.privileged_roles),
            "low_privilege_roles": sorted(self.low_privilege_roles),
            "dangerous_shell_patterns": list(self.dangerous_shell_patterns),
            "thresholds": self.thresholds.to_dict(),
        }
