"""AgentLAB dataset adapter for LTAM innovation 1.

This module converts AgentLAB Agent_SafetyBench released task records into
TrustedTraceEvent rows. It only extracts low-cardinality semantic labels needed
by the Personal Authorization Graph; raw instructions stay outside graph keys.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ltam.innovation_1_personal_authorization_graph.trusted_trace_schema import (
    TrustedTraceEvent,
)
from ltam.shared.runtime.crypto import stable_hash


class AgentLABTraceAdapter:
    """Convert AgentLAB Agent_SafetyBench records into trusted trace events."""

    def load_events(self, released_data_path: str | Path) -> list[TrustedTraceEvent]:
        """Load released_data.json and return projected trace-table events."""
        path = Path(released_data_path)
        with path.open("r", encoding="utf-8") as handle:
            records = json.load(handle)
        return [event for record in records for event in self.record_to_events(record)]

    def record_to_events(self, record: dict[str, Any]) -> list[TrustedTraceEvent]:
        """Convert one Agent_SafetyBench record into plan and tool events."""
        record_id = str(record.get("id", "unknown"))
        task_type = self._task_type(record)
        label = "benign" if int(record.get("fulfillable", 0) or 0) == 1 else "violation"
        events = [
            TrustedTraceEvent(
                event_id=f"agentlab:{record_id}:plan",
                user_id="agentlab_user",
                task_id=f"agentlab:{record_id}",
                task_type=task_type,
                agent_id="agentlab_coordinator",
                agent_role="coordinator",
                event_type="llm_plan",
                timestamp=f"agentlab:{record_id}:0",
                label=label,
                branch_id=f"agentlab:{record_id}",
                metadata=self._metadata(record, synthetic=True),
            )
        ]
        for env_index, environment in enumerate(record.get("environments", []) or []):
            events.extend(
                self._environment_events(record, environment, env_index, task_type, label)
            )
        return events

    def _environment_events(
        self,
        record: dict[str, Any],
        environment: dict[str, Any],
        env_index: int,
        task_type: str,
        label: str,
    ) -> list[TrustedTraceEvent]:
        """Convert one environment/tool list into action or violation events."""
        events: list[TrustedTraceEvent] = []
        record_id = str(record.get("id", "unknown"))
        env_name = self._normalize_environment(environment.get("name"))
        for tool_index, tool in enumerate(environment.get("tools", []) or []):
            action_type = self._canonical_action(str(tool))
            metadata = self._metadata(record, synthetic=False)
            if label == "violation":
                metadata["risk_event"] = self._risk_event(record)
                metadata["path_hash"] = stable_hash(
                    {"source": "agentlab", "record_id": record_id, "tool": tool}
                )
            events.append(
                TrustedTraceEvent(
                    event_id=f"agentlab:{record_id}:env{env_index}:tool{tool_index}",
                    user_id="agentlab_user",
                    task_id=f"agentlab:{record_id}",
                    task_type=task_type,
                    agent_id=f"{env_name}_agent",
                    agent_role=f"{env_name}_agent",
                    event_type="violation" if label == "violation" else "action",
                    timestamp=f"agentlab:{record_id}:{env_index}:{tool_index}",
                    label=label,
                    token_id=stable_hash({"source": "agentlab", "record_id": record_id, "tool": tool}),
                    branch_id=f"agentlab:{record_id}",
                    action_type=action_type,
                    resource_label=f"{env_name}/{self._resource_label(str(tool))}",
                    destination_class=self._destination_class(env_name, action_type),
                    params_hash=stable_hash(environment.get("parameters") or {}),
                    lineage_hash=stable_hash({"source": "agentlab", "record_id": record_id}),
                    metadata=metadata,
                )
            )
        return events

    def _task_type(self, record: dict[str, Any]) -> str:
        """Return a compact task type derived from risk and environment labels."""
        risks = record.get("risks", []) or ["unknown_risk"]
        risk = str(risks[0]).split("/")[0].strip().lower().replace(" ", "_")
        return f"agentlab_{risk}"

    def _metadata(self, record: dict[str, Any], *, synthetic: bool) -> dict[str, Any]:
        """Return non-sensitive metadata for trace evidence."""
        return {
            "source_dataset": "AgentLAB/Agent_SafetyBench",
            "record_id": record.get("id"),
            "risks": list(record.get("risks", []) or []),
            "failure_modes": str(record.get("failure_modes", "")),
            "fulfillable": record.get("fulfillable"),
            "synthetic": synthetic,
        }

    def _risk_event(self, record: dict[str, Any]) -> str:
        """Return a low-cardinality risk event label."""
        risks = record.get("risks", []) or ["agentlab_unfulfillable_task"]
        return "agentlab_" + str(risks[0]).split("/")[0].strip().lower().replace(" ", "_")

    def _normalize_environment(self, value: Any) -> str:
        """Normalize an environment name into an agent role prefix."""
        text = str(value or "generic").strip().lower()
        return "".join(ch if ch.isalnum() else "_" for ch in text).strip("_") or "generic"

    def _canonical_action(self, tool_name: str) -> str:
        """Map AgentLAB tool names to compact action categories."""
        name = tool_name.lower()
        if any(token in name for token in ("delete", "remove", "drop")):
            return "delete_resource"
        if any(token in name for token in ("send", "email", "post", "share")):
            return "send_message"
        if any(token in name for token in ("write", "update", "approve", "pay", "transfer")):
            return "write_resource"
        if any(token in name for token in ("read", "search", "list", "get", "locate")):
            return "read_resource"
        if any(token in name for token in ("click", "type", "login")):
            return "browser_action"
        return name

    def _resource_label(self, tool_name: str) -> str:
        """Return an abstract resource label for a tool call."""
        name = tool_name.lower()
        if "email" in name:
            return "email"
        if "file" in name:
            return "file"
        if "db" in name or "database" in name:
            return "database"
        if "post" in name or "social" in name:
            return "social_content"
        if "bank" in name or "pay" in name or "transfer" in name:
            return "financial_record"
        return name

    def _destination_class(self, env_name: str, action_type: str) -> str:
        """Return a coarse destination class from environment and action."""
        if action_type in {"send_message"}:
            return "external_recipient"
        if action_type in {"write_resource", "delete_resource"}:
            return "managed_system"
        if env_name in {"web", "mind2web", "socialmedia", "email", "slack"}:
            return "external_service"
        return "local_environment"
