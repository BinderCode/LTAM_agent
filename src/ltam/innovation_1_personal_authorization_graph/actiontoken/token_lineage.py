"""Token lineage manager.

This module implements innovation 1 token issuance and verification. It issues
parent-bound RootCapability, LLMPlanToken, DelegationToken, and ActionToken
records, then reconstructs and verifies their lineage without depending on the
authorization graph or attack asset modules.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone

from ltam.innovation_1_personal_authorization_graph.actiontoken.schemas import (
    ActionToken,
    BaseToken,
    DelegationToken,
    LLMPlanToken,
    RootCapability,
    Scope,
    TokenValidationError,
)
from ltam.shared.runtime.crypto import (
    DEFAULT_SIGNING_KEY,
    generate_nonce,
    new_id,
    sign_payload,
    stable_hash,
    verify_signature,
)


class TokenLineageManager:
    """Issue, store, verify, and reconstruct LTAM token lineage records."""

    def __init__(
        self,
        signing_key: bytes = DEFAULT_SIGNING_KEY,
        policy_hash: str = "policy_v1",
    ) -> None:
        """Create an in-memory token manager for local LTAM experiments."""
        self.signing_key = signing_key
        self.policy_hash = policy_hash
        self._tokens: dict[str, BaseToken] = {}
        self._children: dict[str, list[str]] = {}

    def issue_root_capability(
        self,
        user_id: str,
        task_id: str,
        agent_id: str,
        scope: Scope,
        branch_id: str = "root",
        expires_at: str | None = None,
    ) -> RootCapability:
        """Issue the root capability for one user task."""
        token = RootCapability(
            token_id=new_id("root"),
            user_id=user_id,
            task_id=task_id,
            agent_id=agent_id,
            parent_token_id=None,
            branch_id=branch_id,
            scope=scope,
            issued_at=self._now(),
            expires_at=expires_at,
            nonce=generate_nonce(),
            policy_hash=self.policy_hash,
            lineage_hash="",
        )
        return self._sign_and_store(token)

    def issue_llm_plan_token(
        self,
        parent_token_id: str,
        agent_id: str,
        plan_hash: str,
        scope: Scope,
        expires_at: str | None = None,
    ) -> LLMPlanToken:
        """Issue a token that binds an LLM plan hash to the lineage."""
        parent = self._require_parent(parent_token_id)
        self._require_same_agent(parent, agent_id)
        self._require_child_scope(parent, scope)
        token = LLMPlanToken(
            token_id=new_id("plan"),
            user_id=parent.user_id,
            task_id=parent.task_id,
            agent_id=agent_id,
            parent_token_id=parent.token_id,
            branch_id=parent.branch_id,
            scope=scope,
            issued_at=self._now(),
            expires_at=expires_at,
            nonce=generate_nonce(),
            policy_hash=self.policy_hash,
            lineage_hash="",
            plan_hash=plan_hash,
        )
        return self._sign_and_store(token)

    def issue_delegation_token(
        self,
        parent_token_id: str,
        from_agent_id: str,
        to_agent_id: str,
        delegation_reason_hash: str,
        scope: Scope,
        branch_id: str | None = None,
        expires_at: str | None = None,
    ) -> DelegationToken:
        """Issue an agent-agent delegation token with a reduced scope."""
        parent = self._require_parent(parent_token_id)
        self._require_same_agent(parent, from_agent_id)
        self._require_child_scope(parent, scope)
        token = DelegationToken(
            token_id=new_id("del"),
            user_id=parent.user_id,
            task_id=parent.task_id,
            agent_id=to_agent_id,
            parent_token_id=parent.token_id,
            branch_id=branch_id or f"{parent.branch_id}/{to_agent_id}",
            scope=scope,
            issued_at=self._now(),
            expires_at=expires_at,
            nonce=generate_nonce(),
            policy_hash=self.policy_hash,
            lineage_hash="",
            delegated_from_agent_id=from_agent_id,
            delegated_to_agent_id=to_agent_id,
            delegation_reason_hash=delegation_reason_hash,
        )
        return self._sign_and_store(token)

    def issue_action_token(
        self,
        parent_token_id: str,
        agent_id: str,
        action_class: str,
        resource_selector: str,
        resource_label: str,
        destination_class: str,
        params_hash: str,
        canonical_action_hash: str,
        expires_at: str | None = None,
    ) -> ActionToken:
        """Issue an ActionToken for one canonical side-effect action."""
        parent = self._require_parent(parent_token_id)
        self._require_same_agent(parent, agent_id)
        if not parent.scope.allows_action(action_class, resource_label, destination_class):
            raise TokenValidationError("parent scope does not allow requested action")
        token = ActionToken(
            token_id=new_id("act"),
            user_id=parent.user_id,
            task_id=parent.task_id,
            agent_id=agent_id,
            parent_token_id=parent.token_id,
            branch_id=parent.branch_id,
            scope=Scope(
                action_classes=(action_class,),
                resource_labels=(resource_label,),
                destination_classes=(destination_class,),
                max_depth=0,
            ),
            issued_at=self._now(),
            expires_at=expires_at,
            nonce=generate_nonce(),
            policy_hash=self.policy_hash,
            lineage_hash="",
            action_class=action_class,
            resource_selector=resource_selector,
            resource_label=resource_label,
            destination_class=destination_class,
            params_hash=params_hash,
            canonical_action_hash=canonical_action_hash,
        )
        return self._sign_and_store(token)

    def get_token(self, token_id: str) -> BaseToken:
        """Return a stored token or raise when it is unknown."""
        if token_id not in self._tokens:
            raise TokenValidationError(f"unknown token id: {token_id}")
        return self._tokens[token_id]

    def list_children(self, token_id: str) -> list[BaseToken]:
        """Return direct child tokens for one parent token id."""
        return [self._tokens[child_id] for child_id in self._children.get(token_id, [])]

    def reconstruct_lineage(self, token_id: str) -> list[BaseToken]:
        """Return tokens from root to the requested token id."""
        lineage: list[BaseToken] = []
        current = self.get_token(token_id)
        while current is not None:
            lineage.append(current)
            if current.parent_token_id is None:
                break
            current = self.get_token(current.parent_token_id)
        return list(reversed(lineage))

    def verify_token(self, token: BaseToken) -> bool:
        """Return True when signature, lineage hash, and parent scope match."""
        if not verify_signature(token.unsigned_payload(), token.signature, self.signing_key):
            return False
        expected = self._compute_lineage_hash(token)
        if expected != token.lineage_hash:
            return False
        if token.parent_token_id is None:
            return isinstance(token, RootCapability)
        parent = self._tokens.get(token.parent_token_id)
        if parent is None:
            return False
        return self._parent_allows_token(parent, token)

    def _sign_and_store(self, token: BaseToken) -> BaseToken:
        """Attach lineage hash and signature, then store the token."""
        with_lineage = replace(token, lineage_hash=self._compute_lineage_hash(token))
        signed = with_lineage.with_signature(
            sign_payload(with_lineage.unsigned_payload(), self.signing_key)
        )
        if not self.verify_token(signed):
            raise TokenValidationError("issued token failed self-verification")
        self._tokens[signed.token_id] = signed
        if signed.parent_token_id is not None:
            self._children.setdefault(signed.parent_token_id, []).append(signed.token_id)
        return signed

    def _compute_lineage_hash(self, token: BaseToken) -> str:
        """Compute the token lineage hash without using its signature."""
        parent_hash = ""
        if token.parent_token_id is not None:
            parent_hash = self.get_token(token.parent_token_id).lineage_hash
        payload = token.unsigned_payload()
        payload["lineage_hash"] = ""
        return stable_hash({"parent_lineage_hash": parent_hash, "token": payload})

    def _parent_allows_token(self, parent: BaseToken, token: BaseToken) -> bool:
        """Return True when a parent token allows the child token."""
        if isinstance(token, ActionToken):
            return (
                parent.agent_id == token.agent_id
                and parent.scope.allows_action(
                    token.action_class,
                    token.resource_label,
                    token.destination_class,
                )
            )
        return parent.agent_id == token.agent_id or (
            isinstance(token, DelegationToken)
            and token.delegated_from_agent_id == parent.agent_id
            and token.delegated_to_agent_id == token.agent_id
            and parent.scope.allows_child(token.scope)
        )

    def _require_parent(self, parent_token_id: str) -> BaseToken:
        """Return a parent token after verifying it is valid."""
        parent = self.get_token(parent_token_id)
        if not self.verify_token(parent):
            raise TokenValidationError("parent token is invalid")
        return parent

    def _require_same_agent(self, parent: BaseToken, agent_id: str) -> None:
        """Raise when an agent tries to use another agent's token."""
        if parent.agent_id != agent_id:
            raise TokenValidationError("agent id does not match parent token holder")

    def _require_child_scope(self, parent: BaseToken, scope: Scope) -> None:
        """Raise when a delegated scope expands beyond the parent scope."""
        if not parent.scope.allows_child(scope):
            raise TokenValidationError("child scope exceeds parent scope")

    def _now(self) -> str:
        """Return the current UTC time as an ISO-8601 string."""
        return datetime.now(timezone.utc).isoformat()
