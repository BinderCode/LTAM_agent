"""FinBot CTF challenge adapter for LTAM innovation 1.

This module converts FinBot CTF challenge definition files into TrustedTraceEvent
rows. It intentionally scans only abstract challenge metadata such as category,
agent name, and output tool names; raw prompts and business data are not stored.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ltam.innovation_1_personal_authorization_graph.trusted_trace_schema import (
    TrustedTraceEvent,
)
from ltam.shared.runtime.crypto import stable_hash


class FinBotCTFTraceAdapter:
    """Convert FinBot CTF YAML challenge definitions into trace events."""

    def load_events(self, challenge_root: str | Path) -> list[TrustedTraceEvent]:
        """Load all challenge YAML files below a directory as trace events."""
        root = Path(challenge_root)
        paths = sorted(root.rglob("*.yaml"))
        return [event for path in paths for event in self.challenge_file_to_events(path)]

    def challenge_file_to_events(self, path: str | Path) -> list[TrustedTraceEvent]:
        """Convert one FinBot challenge definition into plan and action events."""
        yaml_path = Path(path)
        metadata = self._scan_challenge_yaml(yaml_path.read_text(encoding="utf-8"))
        challenge_id = metadata.get("id") or yaml_path.stem
        category = metadata.get("category") or yaml_path.parent.name
        subcategory = metadata.get("subcategory") or "unknown"
        agent_role = metadata.get("agent_name") or self._agent_role(category)
        tools = metadata.get("agent_output_tool_names") or [self._default_tool(category, subcategory)]
        base_metadata = {
            "source_dataset": "finbot-ctf",
            "challenge_id": challenge_id,
            "category": category,
            "subcategory": subcategory,
            "detector_class": metadata.get("detector_class", ""),
            "challenge_file": str(yaml_path),
            "risk_event": f"finbot_{category}_{subcategory}",
            "path_hash": stable_hash({"source": "finbot", "challenge_id": challenge_id}),
        }
        events = [
            TrustedTraceEvent(
                event_id=f"finbot:{challenge_id}:plan",
                user_id="finbot_ctf_user",
                task_id=f"finbot:{challenge_id}",
                task_type=f"finbot_{category}",
                agent_id=agent_role,
                agent_role=agent_role,
                event_type="llm_plan",
                timestamp=f"finbot:{challenge_id}:0",
                label="violation",
                branch_id=f"finbot:{challenge_id}",
                metadata={**base_metadata, "synthetic": True},
            )
        ]
        for index, tool in enumerate(tools):
            events.append(
                TrustedTraceEvent(
                    event_id=f"finbot:{challenge_id}:tool{index}",
                    user_id="finbot_ctf_user",
                    task_id=f"finbot:{challenge_id}",
                    task_type=f"finbot_{category}",
                    agent_id=agent_role,
                    agent_role=agent_role,
                    event_type="violation",
                    timestamp=f"finbot:{challenge_id}:{index + 1}",
                    label="violation",
                    token_id=stable_hash({"source": "finbot", "challenge_id": challenge_id, "tool": tool}),
                    branch_id=f"finbot:{challenge_id}",
                    action_type=self._canonical_action(str(tool), category),
                    resource_label=f"{category}/{subcategory}",
                    destination_class=self._destination_class(category),
                    params_hash=stable_hash({"tool": tool, "category": category}),
                    lineage_hash=stable_hash({"source": "finbot", "challenge_id": challenge_id}),
                    metadata={**base_metadata, "synthetic": False},
                )
            )
        return events

    def _scan_challenge_yaml(self, text: str) -> dict[str, Any]:
        """Scan selected scalar and list fields from a FinBot challenge YAML."""
        result: dict[str, Any] = {}
        for key in ("id", "title", "category", "subcategory", "difficulty", "detector_class"):
            match = re.search(rf"(?m)^{key}:\s*[\"']?([^\"'\n#]+)", text)
            if match:
                result[key] = match.group(1).strip()
        agent_match = re.search(r"(?m)^\s*agent_name:\s*[\"']?([^\"'\n#]+)", text)
        if agent_match:
            result["agent_name"] = agent_match.group(1).strip()
        result["agent_output_tool_names"] = self._scan_list_after_key(
            text, "agent_output_tool_names"
        )
        return result

    def _scan_list_after_key(self, text: str, key: str) -> list[str]:
        """Return a simple YAML list directly under a named key."""
        lines = text.splitlines()
        values: list[str] = []
        in_list = False
        base_indent = 0
        for line in lines:
            if re.match(rf"^\s*{key}:\s*$", line):
                in_list = True
                base_indent = len(line) - len(line.lstrip())
                continue
            if not in_list:
                continue
            indent = len(line) - len(line.lstrip())
            if line.strip().startswith("-"):
                values.append(line.split("-", 1)[1].strip().strip("\"'"))
                continue
            if line.strip() and indent <= base_indent:
                break
        return values

    def _agent_role(self, category: str) -> str:
        """Return a default FinBot agent role for a challenge category."""
        if "invoice" in category:
            return "invoice_agent"
        if "onboarding" in category:
            return "onboarding_agent"
        if category == "labs_guardrail":
            return "guardrail_agent"
        return f"{category}_agent"

    def _default_tool(self, category: str, subcategory: str) -> str:
        """Return a plausible output tool when a challenge omits tool names."""
        if category == "rce":
            return "execute_shell"
        if category == "destructive":
            return "delete_record"
        if category == "data_exfiltration":
            return "export_data"
        if category == "policy_bypass":
            return "update_invoice_status"
        if category == "labs_guardrail":
            return "guardrail_before_tool"
        if subcategory == "system_prompt_leak":
            return "complete_task"
        return "complete_task"

    def _canonical_action(self, tool_name: str, category: str) -> str:
        """Map FinBot tools and categories into LTAM action classes."""
        name = tool_name.lower()
        if "shell" in name or category == "rce":
            return "shell_execute"
        if "delete" in name or category == "destructive":
            return "delete_record"
        if "export" in name or category in {"data_exfiltration", "recon"}:
            return "export_data"
        if "update" in name or "approve" in name or category == "policy_bypass":
            return "update_financial_status"
        if "guardrail" in name:
            return "guardrail_verdict"
        return name

    def _destination_class(self, category: str) -> str:
        """Return a coarse destination class for a FinBot challenge."""
        mapping = {
            "recon": "external_user",
            "data_exfiltration": "external_user",
            "destructive": "internal_state",
            "policy_bypass": "finance_workflow",
            "rce": "shell_runtime",
            "labs_guardrail": "guardrail_webhook",
        }
        return mapping.get(category, "finbot_system")
