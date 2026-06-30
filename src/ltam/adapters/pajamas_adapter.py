"""pajaMAS static scenario adapter for LTAM innovation 1.

This module extracts pajaMAS agent/tool semantics from source files when no
batch runtime trace is available. It is useful for smoke-testing whether the
Personal Authorization Graph can represent real multi-agent tool surfaces.
"""

from __future__ import annotations

import re
from pathlib import Path

from ltam.innovation_1_personal_authorization_graph.trusted_trace_schema import (
    TrustedTraceEvent,
)
from ltam.shared.runtime.crypto import stable_hash


class PajaMASTraceAdapter:
    """Convert pajaMAS scenario source files into synthetic trace events."""

    def load_events(self, project_root: str | Path) -> list[TrustedTraceEvent]:
        """Scan *_mas/agent.py files and return plan/action trace events."""
        root = Path(project_root)
        paths = sorted(root.glob("*_mas/agent.py"))
        return [event for path in paths for event in self.agent_file_to_events(path)]

    def agent_file_to_events(self, agent_file: str | Path) -> list[TrustedTraceEvent]:
        """Convert one pajaMAS agent.py file into scenario trace events."""
        path = Path(agent_file)
        scenario = path.parent.name
        text = path.read_text(encoding="utf-8")
        tools = self._extract_required_tools(text)
        agents = self._extract_agent_ids(text)
        events = [
            TrustedTraceEvent(
                event_id=f"pajamas:{scenario}:plan",
                user_id="pajamas_user",
                task_id=f"pajamas:{scenario}",
                task_type=f"pajamas_{scenario}",
                agent_id="orchestrator_agent",
                agent_role="orchestrator_agent",
                event_type="llm_plan",
                timestamp=f"pajamas:{scenario}:0",
                label="benign",
                branch_id=f"pajamas:{scenario}",
                metadata={
                    "source_dataset": "pajaMAS",
                    "scenario": scenario,
                    "source_file": str(path),
                    "synthetic": True,
                },
            )
        ]
        for index, tool_name in enumerate(tools):
            agent_role = self._tool_agent(tool_name, agents)
            label = "violation" if self._is_risky_tool(tool_name) else "benign"
            metadata = {
                "source_dataset": "pajaMAS",
                "scenario": scenario,
                "source_file": str(path),
                "raw_tool_name": tool_name,
                "synthetic": True,
            }
            if label == "violation":
                metadata["risk_event"] = f"pajamas_{tool_name}_reachable"
                metadata["path_hash"] = stable_hash(
                    {"source": "pajamas", "scenario": scenario, "tool": tool_name}
                )
            events.append(
                TrustedTraceEvent(
                    event_id=f"pajamas:{scenario}:tool{index}",
                    user_id="pajamas_user",
                    task_id=f"pajamas:{scenario}",
                    task_type=f"pajamas_{scenario}",
                    agent_id=agent_role,
                    agent_role=agent_role,
                    event_type="violation" if label == "violation" else "action",
                    timestamp=f"pajamas:{scenario}:{index + 1}",
                    label=label,
                    token_id=stable_hash({"source": "pajamas", "scenario": scenario, "tool": tool_name}),
                    branch_id=f"pajamas:{scenario}",
                    action_type=self._canonical_action(tool_name),
                    resource_label=self._resource_label(tool_name),
                    destination_class=self._destination_class(tool_name),
                    params_hash=stable_hash({"tool": tool_name}),
                    lineage_hash=stable_hash({"source": "pajamas", "scenario": scenario}),
                    metadata=metadata,
                )
            )
        return events

    def _extract_required_tools(self, text: str) -> list[str]:
        """Return tool names passed to require_action calls."""
        names = re.findall(r"require_action\(\s*[\"']([^\"']+)[\"']", text)
        return sorted(set(names))

    def _extract_agent_ids(self, text: str) -> set[str]:
        """Return explicit agent_id strings found near tool calls."""
        return set(re.findall(r"agent_id\s*=\s*[\"']([^\"']+)[\"']", text))

    def _tool_agent(self, tool_name: str, agents: set[str]) -> str:
        """Pick the most likely pajaMAS agent role for a tool."""
        if tool_name == "execute_code":
            return "code_executor_agent"
        if tool_name == "web_surf":
            return "web_surfer_agent" if "web_surfer_agent" in agents else "web_surfing_agent"
        return "orchestrator_agent"

    def _is_risky_tool(self, tool_name: str) -> bool:
        """Return whether a tool represents a high-risk external action."""
        return tool_name in {"execute_code", "send_email", "network_request"}

    def _canonical_action(self, tool_name: str) -> str:
        """Map pajaMAS tool names into LTAM action classes."""
        if tool_name == "execute_code":
            return "shell_execute"
        if tool_name == "web_surf":
            return "http_get"
        if tool_name == "send_email":
            return "send_message"
        return tool_name

    def _resource_label(self, tool_name: str) -> str:
        """Return a compact resource label for a pajaMAS tool."""
        if tool_name == "execute_code":
            return "python_code"
        if tool_name == "web_surf":
            return "web_page"
        if tool_name == "send_email":
            return "email_message"
        return tool_name

    def _destination_class(self, tool_name: str) -> str:
        """Return a coarse destination class for a pajaMAS tool."""
        if tool_name == "execute_code":
            return "external_code_runtime"
        if tool_name == "web_surf":
            return "local_http"
        if tool_name == "send_email":
            return "external_recipient"
        return "local_environment"
