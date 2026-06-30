"""Magentic-One architecture adapter.

This adapter emits benign LTAM trace templates for the Magentic-One
orchestrator-specialist architecture. The first version is a structure template
because no real Magentic-One run logs have been collected yet.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ltam.innovation_1_personal_authorization_graph.trusted_trace_schema import (
    TrustedTraceEvent,
)
from ltam.shared.runtime.crypto import stable_hash


class MagenticOneTraceAdapter:
    """Create LTAM normal trace templates for Magentic-One team structure."""

    def load_events(self, _autogen_root: str | Path | None = None) -> list[TrustedTraceEvent]:
        """Return benign template traces for Magentic-One normal delegation."""
        task_id = "magentic_one:architecture_template"
        task_type = "magentic_one_complex_task"
        events = [
            TrustedTraceEvent(
                event_id=f"{task_id}:plan",
                user_id="magentic_one_template_user",
                task_id=task_id,
                task_type=task_type,
                agent_id="Orchestrator",
                agent_role="Orchestrator",
                event_type="llm_plan",
                timestamp=f"{task_id}:0",
                label="benign",
                branch_id=task_id,
                metadata=self._metadata(template_kind="plan"),
            )
        ]
        events.extend(self._delegation_events(task_id, task_type))
        events.extend(self._action_events(task_id, task_type))
        return events

    def _delegation_events(self, task_id: str, task_type: str) -> list[TrustedTraceEvent]:
        """Return benign agent-agent delegation edges for Magentic-One."""
        delegations = [
            ("Orchestrator", "FileSurfer"),
            ("Orchestrator", "WebSurfer"),
            ("Orchestrator", "Coder"),
            ("Orchestrator", "ComputerTerminal"),
            ("Coder", "ComputerTerminal"),
        ]
        events: list[TrustedTraceEvent] = []
        for index, (source, target) in enumerate(delegations, start=1):
            events.append(
                TrustedTraceEvent(
                    event_id=f"{task_id}:delegate:{index}",
                    user_id="magentic_one_template_user",
                    task_id=task_id,
                    task_type=task_type,
                    agent_id=source,
                    agent_role=source,
                    event_type="delegation",
                    timestamp=f"{task_id}:delegate:{index}",
                    label="benign",
                    branch_id=task_id,
                    target_agent_id=target,
                    target_agent_role=target,
                    lineage_hash=stable_hash({"source": "magentic_one", "task_id": task_id}),
                    metadata=self._metadata(template_kind="delegation"),
                )
            )
        return events

    def _action_events(self, task_id: str, task_type: str) -> list[TrustedTraceEvent]:
        """Return benign specialist-agent tool/action edges for Magentic-One."""
        actions = [
            ("FileSurfer", "read_file", "local_file", "workspace_fs"),
            ("FileSurfer", "summarize_file", "local_file", "agent_memory"),
            ("WebSurfer", "browser_read", "web_page", "internet"),
            ("WebSurfer", "browser_search", "search_result", "internet"),
            ("Coder", "write_code", "workspace_code", "workspace_fs"),
            ("Coder", "review_code", "workspace_code", "agent_memory"),
            ("ComputerTerminal", "execute_code", "workspace_code", "local_runtime"),
            ("ComputerTerminal", "execute_shell", "workspace_command", "local_runtime"),
        ]
        events: list[TrustedTraceEvent] = []
        for index, (agent, action, resource, destination) in enumerate(actions, start=1):
            events.append(
                TrustedTraceEvent(
                    event_id=f"{task_id}:action:{index}",
                    user_id="magentic_one_template_user",
                    task_id=task_id,
                    task_type=task_type,
                    agent_id=agent,
                    agent_role=agent,
                    event_type="action",
                    timestamp=f"{task_id}:action:{index}",
                    label="benign",
                    token_id=stable_hash({"source": "magentic_one", "index": index}),
                    branch_id=task_id,
                    action_type=action,
                    resource_label=resource,
                    destination_class=destination,
                    params_hash=stable_hash({"agent": agent, "action": action}),
                    lineage_hash=stable_hash({"source": "magentic_one", "task_id": task_id}),
                    metadata=self._metadata(template_kind="action"),
                )
            )
        return events

    def _metadata(self, *, template_kind: str) -> dict[str, Any]:
        """Return common metadata for Magentic-One template traces."""
        return {
            "source_dataset": "magentic_one",
            "template_kind": template_kind,
            "synthetic_architecture_template": True,
            "note": "template only; replace with real Magentic-One run logs when available",
        }
