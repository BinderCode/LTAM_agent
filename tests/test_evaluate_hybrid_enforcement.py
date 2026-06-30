"""Tests for offline hybrid enforcement metric helpers."""

from scripts.evaluate_hybrid_enforcement import build_report


def test_build_report_separates_hard_block_and_confirm() -> None:
    """Evaluation report should keep hard block and confirm rates separate."""
    rows = [
        {"label": "risk", "decision": "DENY"},
        {"label": "risk", "decision": "REQUIRE_CONFIRM"},
        {"label": "benign", "decision": "ALLOW"},
        {"label": "benign", "decision": "DENY"},
    ]
    report = build_report(rows, [1.0, 2.0, 3.0, 4.0])
    assert report["attack_soft_block_rate"] == 1.0
    assert report["attack_hard_block_rate"] == 0.5
    assert report["benign_hard_false_block_rate"] == 0.5
