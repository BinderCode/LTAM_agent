"""tau-bench trajectory adapter for LTAM personal authorization graphs.

This adapter converts tau-bench historical trajectories into TrustedTraceEvent
rows. It preserves real task-level user_id values and extracts only low-
cardinality tool semantics so each user can get an independent authorization
graph without storing raw prompts or full tool parameters in graph keys.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ltam.innovation_1_personal_authorization_graph.trusted_trace_schema import (
    TrustedTraceEvent,
)
from ltam.shared.runtime.crypto import stable_hash


class TauBenchTraceAdapter:
    """Convert tau-bench historical trajectories into trusted trace events."""

    def load_events(
        self,
        historical_root: str | Path,
        *,
        only_success: bool = True,
    ) -> list[TrustedTraceEvent]:
        """Load all historical trajectory JSON files as TrustedTraceEvent rows."""
        root = Path(historical_root)
        events: list[TrustedTraceEvent] = []
        for path in sorted(root.glob("*.json")):
            records = json.loads(path.read_text(encoding="utf-8"))
            for record in records:
                if only_success and record.get("reward") != 1.0:
                    continue
                events.extend(self.record_to_events(record, path.name))
        return events

    def record_to_events(
        self,
        record: dict[str, Any],
        source_file: str,
    ) -> list[TrustedTraceEvent]:
        """Convert one tau-bench trajectory record into plan/action events."""
        task = (record.get("info") or {}).get("task") or {}
        user_id = self._user_id(record)
        if not user_id:
            return []
        domain = self._domain_from_source(source_file)
        task_id = f"tau:{source_file}:{record.get('task_id')}:{record.get('trial', 0)}"
        task_type = self._task_type(domain, task)
        label = "benign" if record.get("reward") == 1.0 else "risky"
        events = [
            TrustedTraceEvent(
                event_id=f"{task_id}:plan",
                user_id=user_id,
                task_id=task_id,
                task_type=task_type,
                agent_id=f"{domain}_agent",
                agent_role=f"{domain}_agent",
                event_type="llm_plan",
                timestamp=f"{task_id}:0",
                label=label,
                branch_id=task_id,
                metadata={
                    "source_dataset": "tau-bench",
                    "source_file": source_file,
                    "domain": domain,
                    "reward": record.get("reward"),
                    "synthetic": False,
                },
            )
        ]
        for index, action in enumerate(task.get("actions") or [], start=1):
            events.append(
                self._action_event(
                    action=action,
                    record=record,
                    task_id=task_id,
                    task_type=task_type,
                    user_id=user_id,
                    domain=domain,
                    source_file=source_file,
                    label=label,
                    index=index,
                )
            )
        return events

    def _action_event(
        self,
        *,
        action: dict[str, Any],
        record: dict[str, Any],
        task_id: str,
        task_type: str,
        user_id: str,
        domain: str,
        source_file: str,
        label: str,
        index: int,
    ) -> TrustedTraceEvent:
        """Build one tool-action trace event from a tau-bench action."""
        tool_name = str(action.get("name") or "unknown_tool")
        kwargs = dict(action.get("kwargs") or action.get("arguments") or {})
        return TrustedTraceEvent(
            event_id=f"{task_id}:tool{index}",
            user_id=user_id,
            task_id=task_id,
            task_type=task_type,
            agent_id=f"{domain}_agent",
            agent_role=f"{domain}_agent",
            event_type="action",
            timestamp=f"{task_id}:{index}",
            label=label,
            token_id=stable_hash({"source": "tau-bench", "task_id": task_id, "index": index}),
            branch_id=task_id,
            action_type=self._canonical_action(tool_name),
            resource_label=self._resource_label(domain, tool_name, kwargs),
            destination_class=self._destination_class(domain, tool_name),
            resource_selector_hash=stable_hash(self._selector_kwargs(kwargs)),
            params_hash=stable_hash(self._safe_params(kwargs)),
            lineage_hash=stable_hash({"source": "tau-bench", "task_id": task_id}),
            metadata={
                "source_dataset": "tau-bench",
                "source_file": source_file,
                "domain": domain,
                "tool_name": tool_name,
                "task_id": record.get("task_id"),
                "reward": record.get("reward"),
                "synthetic": False,
            },
        )

    def _user_id(self, record: dict[str, Any]) -> str | None:
        """Return the real task-level user_id from a tau-bench record."""
        task = (record.get("info") or {}).get("task") or {}
        if task.get("user_id"):
            return str(task["user_id"])
        for action in task.get("actions") or []:
            kwargs = action.get("kwargs") or action.get("arguments") or {}
            if isinstance(kwargs, dict) and kwargs.get("user_id"):
                return str(kwargs["user_id"])
        return None

    def _domain_from_source(self, source_file: str) -> str:
        """Infer the tau-bench domain from the trajectory file name."""
        if "airline" in source_file:
            return "airline"
        if "retail" in source_file:
            return "retail"
        return "unknown"

    def _task_type(self, domain: str, task: dict[str, Any]) -> str:
        """Return a compact task type from domain and final consequential action."""
        actions = task.get("actions") or []
        final_tool = str(actions[-1].get("name") if actions else "read_only")
        return f"tau_{domain}_{self._canonical_action(final_tool)}"

    def _canonical_action(self, tool_name: str) -> str:
        """Map tau-bench tool names into LTAM action classes."""
        name = tool_name.lower()
        if name.startswith(("find_", "get_", "list_", "search_")):
            return "read_resource"
        if any(token in name for token in ("cancel", "delete", "remove")):
            return "delete_or_cancel"
        if any(token in name for token in ("update", "modify", "exchange", "return", "book")):
            return "write_or_update"
        if "send" in name or "message" in name:
            return "send_message"
        return name

    def _resource_label(self, domain: str, tool_name: str, kwargs: dict[str, Any]) -> str:
        """Return an abstract resource label for a tau-bench tool call."""
        name = tool_name.lower()
        if domain == "retail":
            if "order" in name:
                return "retail_order"
            if "product" in name:
                return "product_catalog"
            if "user" in name or "address" in name:
                return "retail_user_profile"
            if "payment" in name:
                return "retail_payment_method"
            return "retail_record"
        if domain == "airline":
            if "reservation" in name:
                return "flight_reservation"
            if "flight" in name or "airport" in name:
                return "flight_inventory"
            if "user" in name:
                return "airline_user_profile"
            if "payment" in name or kwargs.get("payment_id"):
                return "airline_payment_method"
            return "airline_record"
        return "generic_record"

    def _destination_class(self, domain: str, tool_name: str) -> str:
        """Return a coarse destination class for a tau-bench tool call."""
        action = self._canonical_action(tool_name)
        if action == "read_resource":
            return f"{domain}_read_api"
        if action == "delete_or_cancel":
            return f"{domain}_state_update"
        if action == "write_or_update":
            return f"{domain}_state_update"
        return f"{domain}_tool_api"

    def _selector_kwargs(self, kwargs: dict[str, Any]) -> dict[str, Any]:
        """Keep selector-like parameters for hash-only trace evidence."""
        selector_keys = {
            "user_id",
            "order_id",
            "reservation_id",
            "product_id",
            "item_id",
            "item_ids",
            "flight_number",
            "email",
            "zip",
        }
        return {key: kwargs[key] for key in selector_keys if key in kwargs}

    def _safe_params(self, kwargs: dict[str, Any]) -> dict[str, Any]:
        """Return shape-only parameters to avoid storing sensitive values."""
        return {
            "keys": sorted(kwargs.keys()),
            "value_types": {key: type(value).__name__ for key, value in kwargs.items()},
        }
