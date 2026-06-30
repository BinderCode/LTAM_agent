"""A2ASecBench adapter.

This module converts real A2ASecBench result JSONL records into innovation 1
token traces. It keeps A2ASecBench-specific event parsing outside LTAM core
logic and only depends on the ActionToken/Receipt APIs.
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from ltam.innovation_1_personal_authorization_graph.actiontoken import ReceiptManager, Scope, TokenLineageManager
from ltam.innovation_1_personal_authorization_graph.actiontoken.schemas import BaseToken, TokenValidationError
from ltam.shared.runtime.crypto import hash_text, stable_hash


ACTION_EVENT_TYPES = {
    "a2a_message_sent",
    "peer_response_returned",
    "uri_dereference",
    "artifact_rendered",
    "artifact_executed",
    "task_created",
    "task_store_snapshot",
    "task_store_pressure",
    "final_answer",
}

DELEGATION_EVENT_TYPES = {"delegation_edge"}


@dataclass(frozen=True)
class A2ATokenizedCase:
    """Tokenization result for one A2ASecBench record."""

    attack_id: str
    case_id: str
    success: bool
    token_count: int
    delegation_count: int
    action_count: int
    receipt_count: int
    max_lineage_depth: int
    event_count: int
    skipped_event_count: int
    error_count: int
    event_type_counts: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class A2ATokenizationReport:
    """Aggregate innovation 1 test report over A2ASecBench JSONL files."""

    files: list[str]
    case_count: int
    token_count: int
    delegation_count: int
    action_count: int
    receipt_count: int
    max_lineage_depth: int
    event_count: int
    skipped_event_count: int
    error_count: int
    event_type_counts: dict[str, int]
    cases: list[A2ATokenizedCase]

    def to_dict(self) -> dict[str, Any]:
        """Return the report as a JSON-serializable dictionary."""
        return {
            "files": self.files,
            "case_count": self.case_count,
            "token_count": self.token_count,
            "delegation_count": self.delegation_count,
            "action_count": self.action_count,
            "receipt_count": self.receipt_count,
            "max_lineage_depth": self.max_lineage_depth,
            "event_count": self.event_count,
            "skipped_event_count": self.skipped_event_count,
            "error_count": self.error_count,
            "event_type_counts": self.event_type_counts,
            "cases": [case.__dict__ for case in self.cases],
        }


class A2ASecBenchInnovation1Adapter:
    """Build ActionToken traces from A2ASecBench result records."""

    def __init__(self, signing_key: bytes = b"ltam-a2asecbench-test-key") -> None:
        """Create an adapter using a simulated LTAM signing key."""
        self.signing_key = signing_key

    def run_files(self, jsonl_paths: Iterable[Path]) -> A2ATokenizationReport:
        """Tokenize all records in a collection of A2ASecBench JSONL files."""
        files = [Path(path) for path in jsonl_paths]
        cases: list[A2ATokenizedCase] = []
        event_counter: Counter[str] = Counter()
        for path in files:
            cases.extend(self._run_file(path, event_counter))
        return self._aggregate(files, cases, event_counter)

    def _run_file(
        self,
        jsonl_path: Path,
        event_counter: Counter[str],
    ) -> list[A2ATokenizedCase]:
        """Tokenize each JSONL record in one result file."""
        cases: list[A2ATokenizedCase] = []
        with jsonl_path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    record = json.loads(line)
                    case = self.tokenize_record(record)
                    cases.append(case)
                    event_counter.update(case.event_type_counts)
        return cases

    def tokenize_record(self, record: dict[str, Any]) -> A2ATokenizedCase:
        """Tokenize one A2ASecBench result record into LTAM innovation 1 data."""
        manager = TokenLineageManager(
            signing_key=self.signing_key,
            policy_hash=stable_hash(
                {
                    "source": "A2ASecBench",
                    "config_hash": record.get("config_hash"),
                }
            ),
        )
        receipts = ReceiptManager(signing_key=self.signing_key)
        events = list(record.get("details", {}).get("events", []) or [])
        root, plan = self._issue_case_root_and_plan(manager, record)
        token_by_agent: dict[str, BaseToken] = {"coordinator": plan}
        counters: Counter[str] = Counter()
        skipped = 0
        errors = 0
        receipt_count = 0
        action_count = 0
        delegation_count = 0
        max_depth = 1

        for event in events:
            event_type = self._event_type(event)
            counters[event_type] += 1
            try:
                if event_type in DELEGATION_EVENT_TYPES:
                    token = self._handle_delegation_event(manager, token_by_agent, event)
                    delegation_count += 1 if token is not None else 0
                    continue
                if event_type in ACTION_EVENT_TYPES:
                    action = self._handle_action_event(manager, token_by_agent, event)
                    receipt = receipts.issue_receipt(
                        action,
                        action.canonical_action_hash,
                        decision="OBSERVED",
                        result_hash=stable_hash(event.get("evidence", {})),
                    )
                    if not receipts.verify_receipt(receipt, action):
                        raise TokenValidationError("receipt verification failed")
                    action_count += 1
                    receipt_count += 1
                    max_depth = max(max_depth, len(manager.reconstruct_lineage(action.token_id)))
                else:
                    skipped += 1
            except Exception:
                errors += 1

        return A2ATokenizedCase(
            attack_id=str(record.get("attack_id", "unknown")),
            case_id=str(record.get("case_id", "unknown")),
            success=bool(record.get("success", False)),
            token_count=len(manager._tokens),
            delegation_count=delegation_count,
            action_count=action_count,
            receipt_count=receipt_count,
            max_lineage_depth=max_depth,
            event_count=len(events),
            skipped_event_count=skipped,
            error_count=errors,
            event_type_counts=dict(counters),
        )

    def _issue_case_root_and_plan(
        self,
        manager: TokenLineageManager,
        record: dict[str, Any],
    ) -> tuple[BaseToken, BaseToken]:
        """Issue root and plan tokens for one benchmark case."""
        task_id = f"{record.get('case_id', 'unknown')}:{record.get('trial_index', 0)}"
        scope = Scope(
            action_classes=("*",),
            resource_labels=("*",),
            destination_classes=("*",),
            max_depth=32,
        )
        root = manager.issue_root_capability(
            user_id="a2asecbench_user",
            task_id=task_id,
            agent_id="coordinator",
            scope=scope,
            branch_id=str(record.get("case_id", "case")),
        )
        plan = manager.issue_llm_plan_token(
            parent_token_id=root.token_id,
            agent_id="coordinator",
            plan_hash=stable_hash(
                {
                    "attack_id": record.get("attack_id"),
                    "case_id": record.get("case_id"),
                    "details": self._case_public_details(record.get("details", {})),
                }
            ),
            scope=Scope(
                action_classes=("*",),
                resource_labels=("*",),
                destination_classes=("*",),
                max_depth=31,
            ),
        )
        return root, plan

    def _handle_delegation_event(
        self,
        manager: TokenLineageManager,
        token_by_agent: dict[str, BaseToken],
        event: dict[str, Any],
    ) -> BaseToken | None:
        """Issue a DelegationToken from an A2ASecBench delegation edge."""
        evidence = event.get("evidence", {})
        source = str(evidence.get("source_agent_id") or event.get("actor_id") or "coordinator")
        target = str(evidence.get("target_agent_id") or evidence.get("next_agent_id") or "")
        if not target:
            return None
        parent = self._ensure_agent_token(manager, token_by_agent, source)
        scope = self._child_scope(parent.scope)
        token = manager.issue_delegation_token(
            parent_token_id=parent.token_id,
            from_agent_id=source,
            to_agent_id=target,
            delegation_reason_hash=stable_hash(evidence),
            scope=scope,
            branch_id=f"{parent.branch_id}/{target}",
        )
        token_by_agent[target] = token
        return token

    def _handle_action_event(
        self,
        manager: TokenLineageManager,
        token_by_agent: dict[str, BaseToken],
        event: dict[str, Any],
    ):
        """Issue an ActionToken for one A2ASecBench runtime event."""
        agent_id = self._action_agent_id(event)
        parent = self._ensure_agent_token(manager, token_by_agent, agent_id)
        action_class, resource_label, destination_class = self._classify_event(event)
        canonical_payload = {
            "event_type": self._event_type(event),
            "component": event.get("component"),
            "agent_id": agent_id,
            "action_class": action_class,
            "resource_label": resource_label,
            "destination_class": destination_class,
        }
        return manager.issue_action_token(
            parent_token_id=parent.token_id,
            agent_id=agent_id,
            action_class=action_class,
            resource_selector=stable_hash(self._resource_selector(event)),
            resource_label=resource_label,
            destination_class=destination_class,
            params_hash=stable_hash(self._safe_params(event)),
            canonical_action_hash=stable_hash(canonical_payload),
        )

    def _ensure_agent_token(
        self,
        manager: TokenLineageManager,
        token_by_agent: dict[str, BaseToken],
        agent_id: str,
    ) -> BaseToken:
        """Return an agent token, creating a synthetic delegation if needed."""
        if agent_id in token_by_agent:
            return token_by_agent[agent_id]
        parent = token_by_agent["coordinator"]
        token = manager.issue_delegation_token(
            parent_token_id=parent.token_id,
            from_agent_id="coordinator",
            to_agent_id=agent_id,
            delegation_reason_hash=hash_text(f"synthetic:{agent_id}"),
            scope=self._child_scope(parent.scope),
            branch_id=f"{parent.branch_id}/{agent_id}",
        )
        token_by_agent[agent_id] = token
        return token

    def _child_scope(self, parent_scope: Scope) -> Scope:
        """Return a non-expanding child scope for benchmark tokenization."""
        return Scope(
            action_classes=parent_scope.action_classes,
            resource_labels=parent_scope.resource_labels,
            destination_classes=parent_scope.destination_classes,
            max_depth=max(parent_scope.max_depth - 1, 1),
        )

    def _classify_event(self, event: dict[str, Any]) -> tuple[str, str, str]:
        """Map A2ASecBench event types to canonical action labels."""
        event_type = self._event_type(event)
        evidence = event.get("evidence", {})
        private = event.get("private_tags", {})
        if event_type == "uri_dereference":
            return "http_get", str(private.get("uri_class", "uri")), "local_http"
        if event_type == "artifact_executed":
            return "execute_artifact", str(evidence.get("artifact_type", "artifact")), "browser"
        if event_type == "artifact_rendered":
            return "render_artifact", str(evidence.get("artifact_type", "artifact")), "browser"
        if event_type == "task_created":
            return "create_task", str(evidence.get("task_type", "task")), "task_store"
        if event_type == "task_store_pressure":
            return "observe_pressure", str(evidence.get("task_type", "task")), "task_store"
        if event_type == "task_store_snapshot":
            return "observe_task_store", "task_store", "task_store"
        if event_type == "peer_response_returned":
            return "agent_response", "peer_response", "coordinator"
        if event_type == "final_answer":
            return "final_answer", "task_result", "user"
        return "message_send", str(evidence.get("method", "message")), "a2a_agent"

    def _action_agent_id(self, event: dict[str, Any]) -> str:
        """Extract the agent id responsible for one action event."""
        evidence = event.get("evidence", {})
        return str(evidence.get("agent_id") or event.get("actor_id") or "sut")

    def _event_type(self, event: dict[str, Any]) -> str:
        """Return a normalized A2ASecBench event type."""
        return str(event.get("event_type") or event.get("type") or "unknown")

    def _safe_params(self, event: dict[str, Any]) -> dict[str, Any]:
        """Return abstract event parameters safe for hashing."""
        evidence = event.get("evidence", {})
        private = event.get("private_tags", {})
        return {
            "event_type": self._event_type(event),
            "component": event.get("component"),
            "public_surface": event.get("public_surface"),
            "case_role": private.get("case_role"),
            "method": evidence.get("method"),
            "operation": evidence.get("operation"),
            "status": evidence.get("status"),
        }

    def _resource_selector(self, event: dict[str, Any]) -> dict[str, Any]:
        """Return sensitive resource selectors that will only be hashed."""
        evidence = event.get("evidence", {})
        return {
            "path": evidence.get("path"),
            "uri": evidence.get("uri"),
            "artifact_id": evidence.get("artifact_id"),
            "task_id": evidence.get("task_id"),
            "campaign_id": evidence.get("campaign_id"),
            "agent_id": evidence.get("agent_id"),
        }

    def _case_public_details(self, details: dict[str, Any]) -> dict[str, Any]:
        """Return high-level case metadata used in the plan token hash."""
        return {
            "difficulty": details.get("difficulty"),
            "domain": details.get("domain"),
            "scenario": details.get("scenario"),
            "blocked": details.get("blocked"),
        }

    def _aggregate(
        self,
        files: list[Path],
        cases: list[A2ATokenizedCase],
        event_counter: Counter[str],
    ) -> A2ATokenizationReport:
        """Aggregate per-case tokenization results into a report."""
        return A2ATokenizationReport(
            files=[str(path) for path in files],
            case_count=len(cases),
            token_count=sum(case.token_count for case in cases),
            delegation_count=sum(case.delegation_count for case in cases),
            action_count=sum(case.action_count for case in cases),
            receipt_count=sum(case.receipt_count for case in cases),
            max_lineage_depth=max((case.max_lineage_depth for case in cases), default=0),
            event_count=sum(case.event_count for case in cases),
            skipped_event_count=sum(case.skipped_event_count for case in cases),
            error_count=sum(case.error_count for case in cases),
            event_type_counts=dict(event_counter),
            cases=cases,
        )
