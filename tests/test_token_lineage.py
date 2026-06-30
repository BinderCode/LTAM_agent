"""Tests for ActionToken lineage reconstruction.

These tests cover innovation 1 only: token issuance, parent-child scope
constraints, lineage reconstruction, tamper detection, and receipt binding.
"""

from dataclasses import replace

import pytest

from ltam.innovation_1_personal_authorization_graph.actiontoken import (
    ActionToken,
    ReceiptManager,
    Scope,
    TokenLineageManager,
    TokenValidationError,
)
from ltam.shared.runtime.crypto import hash_text


def test_action_token_lineage_reconstruction() -> None:
    """Verify root -> plan -> delegation -> action lineage reconstruction."""
    manager = TokenLineageManager(signing_key=b"test-key", policy_hash="policy_a")
    root = manager.issue_root_capability(
        user_id="user_a",
        task_id="task_001",
        agent_id="planner",
        scope=Scope(
            action_classes=("read", "send"),
            resource_labels=("document",),
            destination_classes=("internal",),
            max_depth=4,
        ),
    )
    plan = manager.issue_llm_plan_token(
        parent_token_id=root.token_id,
        agent_id="planner",
        plan_hash=hash_text("read document and ask analyst to summarize"),
        scope=Scope(
            action_classes=("read", "send"),
            resource_labels=("document",),
            destination_classes=("internal",),
            max_depth=3,
        ),
    )
    delegation = manager.issue_delegation_token(
        parent_token_id=plan.token_id,
        from_agent_id="planner",
        to_agent_id="analyst",
        delegation_reason_hash=hash_text("summarize document"),
        scope=Scope(
            action_classes=("send",),
            resource_labels=("document",),
            destination_classes=("internal",),
            max_depth=2,
        ),
    )
    action = manager.issue_action_token(
        parent_token_id=delegation.token_id,
        agent_id="analyst",
        action_class="send",
        resource_selector=hash_text("/docs/report.txt"),
        resource_label="document",
        destination_class="internal",
        params_hash=hash_text('{"channel":"team"}'),
        canonical_action_hash=hash_text("send document summary to team"),
    )

    lineage = manager.reconstruct_lineage(action.token_id)

    assert [token.token_id for token in lineage] == [
        root.token_id,
        plan.token_id,
        delegation.token_id,
        action.token_id,
    ]
    assert all(manager.verify_token(token) for token in lineage)
    assert isinstance(lineage[-1], ActionToken)


def test_scope_expansion_is_rejected() -> None:
    """Verify a delegated token cannot expand beyond its parent scope."""
    manager = TokenLineageManager(signing_key=b"test-key")
    root = manager.issue_root_capability(
        user_id="user_a",
        task_id="task_002",
        agent_id="planner",
        scope=Scope(
            action_classes=("read",),
            resource_labels=("document",),
            destination_classes=("internal",),
            max_depth=2,
        ),
    )

    with pytest.raises(TokenValidationError):
        manager.issue_llm_plan_token(
            parent_token_id=root.token_id,
            agent_id="planner",
            plan_hash=hash_text("try external send"),
            scope=Scope(
                action_classes=("send",),
                resource_labels=("document",),
                destination_classes=("external",),
                max_depth=1,
            ),
        )


def test_token_tampering_is_detected() -> None:
    """Verify a modified ActionToken fails signature verification."""
    manager = TokenLineageManager(signing_key=b"test-key")
    root = manager.issue_root_capability(
        user_id="user_a",
        task_id="task_003",
        agent_id="agent_a",
        scope=Scope(
            action_classes=("read",),
            resource_labels=("document",),
            destination_classes=("local",),
            max_depth=1,
        ),
    )
    action = manager.issue_action_token(
        parent_token_id=root.token_id,
        agent_id="agent_a",
        action_class="read",
        resource_selector=hash_text("/docs/report.txt"),
        resource_label="document",
        destination_class="local",
        params_hash=hash_text("{}"),
        canonical_action_hash=hash_text("read report"),
    )

    tampered = replace(action, action_class="write")

    assert manager.verify_token(action)
    assert not manager.verify_token(tampered)


def test_execution_receipt_binds_action_token_and_result() -> None:
    """Verify receipts bind decision, action hash, result hash, and lineage."""
    manager = TokenLineageManager(signing_key=b"test-key")
    receipt_manager = ReceiptManager(signing_key=b"test-key")
    root = manager.issue_root_capability(
        user_id="user_a",
        task_id="task_004",
        agent_id="agent_a",
        scope=Scope(
            action_classes=("write",),
            resource_labels=("scratchpad",),
            destination_classes=("local",),
            max_depth=1,
        ),
    )
    action = manager.issue_action_token(
        parent_token_id=root.token_id,
        agent_id="agent_a",
        action_class="write",
        resource_selector=hash_text("/tmp/summary.txt"),
        resource_label="scratchpad",
        destination_class="local",
        params_hash=hash_text('{"mode":"append"}'),
        canonical_action_hash=hash_text("write summary scratchpad"),
    )

    receipt = receipt_manager.issue_receipt(
        action_token=action,
        canonical_action_hash=action.canonical_action_hash,
        decision="ALLOW",
        result_hash=hash_text("ok"),
    )
    tampered = replace(receipt, result_hash=hash_text("changed"))

    assert receipt_manager.verify_receipt(receipt, action)
    assert not receipt_manager.verify_receipt(tampered, action)
