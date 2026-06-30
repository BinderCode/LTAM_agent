"""ExecutionReceipt generation and verification.

This module implements signed receipts for innovation 1. A receipt binds one
ActionToken, canonical action hash, LTAM decision, result digest, and lineage
hash so downstream experiments can verify which agent action was allowed,
denied, or downgraded.
"""

from __future__ import annotations

from datetime import datetime, timezone

from ltam.innovation_1_personal_authorization_graph.actiontoken.schemas import (
    ActionToken,
    ExecutionReceipt,
    ReceiptValidationError,
)
from ltam.shared.runtime.crypto import (
    DEFAULT_SIGNING_KEY,
    new_id,
    sign_payload,
    stable_hash,
    verify_signature,
)


class ReceiptManager:
    """Create and verify ExecutionReceipt records for ActionTokens."""

    def __init__(self, signing_key: bytes = DEFAULT_SIGNING_KEY) -> None:
        """Create a receipt manager backed by a simulated LTAM signing key."""
        self.signing_key = signing_key

    def issue_receipt(
        self,
        action_token: ActionToken,
        canonical_action_hash: str,
        decision: str,
        result_hash: str,
    ) -> ExecutionReceipt:
        """Issue a signed receipt for an ActionToken decision."""
        if action_token.canonical_action_hash != canonical_action_hash:
            raise ReceiptValidationError("canonical action hash mismatch")
        receipt = ExecutionReceipt(
            receipt_id=new_id("rcpt"),
            action_token_id=action_token.token_id,
            user_id=action_token.user_id,
            task_id=action_token.task_id,
            agent_id=action_token.agent_id,
            branch_id=action_token.branch_id,
            canonical_action_hash=canonical_action_hash,
            decision=decision,
            result_hash=result_hash,
            issued_at=self._now(),
            lineage_hash=self._compute_receipt_lineage_hash(
                action_token,
                canonical_action_hash,
                decision,
                result_hash,
            ),
        )
        signature = sign_payload(receipt.unsigned_payload(), self.signing_key)
        return receipt.with_signature(signature)

    def verify_receipt(
        self,
        receipt: ExecutionReceipt,
        action_token: ActionToken,
    ) -> bool:
        """Return True when a receipt is signed and bound to the action token."""
        if receipt.action_token_id != action_token.token_id:
            return False
        if receipt.canonical_action_hash != action_token.canonical_action_hash:
            return False
        expected = self._compute_receipt_lineage_hash(
            action_token,
            receipt.canonical_action_hash,
            receipt.decision,
            receipt.result_hash,
        )
        if receipt.lineage_hash != expected:
            return False
        return verify_signature(
            receipt.unsigned_payload(),
            receipt.signature,
            self.signing_key,
        )

    def _compute_receipt_lineage_hash(
        self,
        action_token: ActionToken,
        canonical_action_hash: str,
        decision: str,
        result_hash: str,
    ) -> str:
        """Compute a hash binding the receipt to token lineage and result."""
        return stable_hash(
            {
                "action_token_lineage_hash": action_token.lineage_hash,
                "action_token_id": action_token.token_id,
                "canonical_action_hash": canonical_action_hash,
                "decision": decision,
                "result_hash": result_hash,
            }
        )

    def _now(self) -> str:
        """Return the current UTC time as an ISO-8601 string."""
        return datetime.now(timezone.utc).isoformat()
