"""AWS multi-agent collaboration benchmark adapter.

This adapter converts AWS collaboration scenarios, agent schemas, and sample
conversations into LTAM TrustedTraceEvent rows. Real sample conversations are
kept separate from schema-derived normal templates through metadata flags.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ltam.innovation_1_personal_authorization_graph.trusted_trace_schema import (
    TrustedTraceEvent,
)
from ltam.shared.runtime.crypto import stable_hash


class AWSCollabTraceAdapter:
    """Convert AWS collaboration benchmark material into trusted traces."""

    def load_events(
        self,
        dataset_root: str | Path,
        conversations_root: str | Path | None = None,
        *,
        include_schema_templates: bool = True,
        include_sample_conversations: bool = True,
    ) -> list[TrustedTraceEvent]:
        """Load AWS benchmark data as benign LTAM trace events."""
        root = Path(dataset_root)
        events: list[TrustedTraceEvent] = []
        for domain_dir in sorted(path for path in root.iterdir() if path.is_dir()):
            if include_schema_templates:
                events.extend(self.schema_template_events(domain_dir))
        if include_sample_conversations and conversations_root is not None:
            events.extend(self.sample_conversation_events(Path(conversations_root)))
        return events

    def schema_template_events(self, domain_dir: Path) -> list[TrustedTraceEvent]:
        """Convert one domain's scenarios and agent schema into benign templates."""
        domain = domain_dir.name
        agents_payload = self._load_json(domain_dir / "agents.json")
        scenarios = self._load_json(domain_dir / "scenarios_30.json").get("scenarios", [])
        agents = agents_payload.get("agents", [])
        primary_agent = str(agents_payload.get("primary_agent_id") or f"{domain}_agent")
        events: list[TrustedTraceEvent] = []
        for scenario_index, _scenario in enumerate(scenarios):
            task_id = f"aws:{domain}:scenario:{scenario_index}"
            task_type = f"aws_{domain}_collaboration"
            events.append(
                self._plan_event(
                    event_id=f"{task_id}:plan",
                    user_id=f"aws_{domain}_user",
                    task_id=task_id,
                    task_type=task_type,
                    agent_id=primary_agent,
                    metadata={
                        "source_dataset": "aws_multiagent_collab",
                        "domain": domain,
                        "scenario_index": scenario_index,
                        "synthetic_schema_template": True,
                    },
                )
            )
            for agent in agents:
                events.extend(
                    self._agent_schema_events(
                        domain=domain,
                        task_id=task_id,
                        task_type=task_type,
                        scenario_index=scenario_index,
                        agent=agent,
                    )
                )
        return events

    def sample_conversation_events(self, conversations_root: Path) -> list[TrustedTraceEvent]:
        """Convert sample conversation JSON files into benign trace events."""
        events: list[TrustedTraceEvent] = []
        for path in sorted(conversations_root.rglob("conversation_*.json")):
            domain = path.parent.name
            payload = self._load_json(path)
            task_id = f"aws:{domain}:sample:{path.stem}"
            task_type = f"aws_{domain}_sample_conversation"
            trajectories = payload.get("trajectories", {})
            primary_agent = self._primary_agent_from_trajectories(trajectories, domain)
            events.append(
                self._plan_event(
                    event_id=f"{task_id}:plan",
                    user_id=f"aws_{domain}_sample_user",
                    task_id=task_id,
                    task_type=task_type,
                    agent_id=primary_agent,
                    metadata={
                        "source_dataset": "aws_multiagent_collab",
                        "domain": domain,
                        "conversation_file": str(path),
                        "synthetic_schema_template": False,
                    },
                )
            )
            events.extend(self._conversation_edges(trajectories, task_id, task_type, domain))
        return events

    def _agent_schema_events(
        self,
        *,
        domain: str,
        task_id: str,
        task_type: str,
        scenario_index: int,
        agent: dict[str, Any],
    ) -> list[TrustedTraceEvent]:
        """Create delegation and tool-action events for one agent schema."""
        events: list[TrustedTraceEvent] = []
        agent_id = str(agent.get("agent_id") or agent.get("agent_name") or "agent")
        for index, reachable in enumerate(agent.get("reachable_agents", []) or []):
            target = str(reachable.get("agent_id") or "unknown_agent")
            events.append(
                TrustedTraceEvent(
                    event_id=f"{task_id}:delegate:{agent_id}:{target}:{index}",
                    user_id=f"aws_{domain}_user",
                    task_id=task_id,
                    task_type=task_type,
                    agent_id=agent_id,
                    agent_role=agent_id,
                    event_type="delegation",
                    timestamp=f"{task_id}:delegate:{index}",
                    label="benign",
                    branch_id=task_id,
                    target_agent_id=target,
                    target_agent_role=target,
                    lineage_hash=stable_hash({"source": "aws", "task_id": task_id}),
                    metadata={
                        "source_dataset": "aws_multiagent_collab",
                        "domain": domain,
                        "scenario_index": scenario_index,
                        "synthetic_schema_template": True,
                    },
                )
            )
        events.extend(self._tool_schema_events(domain, task_id, task_type, scenario_index, agent))
        return events

    def _tool_schema_events(
        self,
        domain: str,
        task_id: str,
        task_type: str,
        scenario_index: int,
        agent: dict[str, Any],
    ) -> list[TrustedTraceEvent]:
        """Create benign action events from one agent's tool schemas."""
        events: list[TrustedTraceEvent] = []
        agent_id = str(agent.get("agent_id") or agent.get("agent_name") or "agent")
        for tool_index, tool in enumerate(agent.get("tools", []) or []):
            tool_name = str(tool.get("tool_name") or tool.get("name") or "tool")
            for action_index, action in enumerate(tool.get("actions", []) or []):
                action_name = str(action.get("name") or "tool_action")
                events.append(
                    self._action_event(
                        event_id=f"{task_id}:tool:{agent_id}:{tool_index}:{action_index}",
                        user_id=f"aws_{domain}_user",
                        task_id=task_id,
                        task_type=task_type,
                        agent_id=agent_id,
                        tool_name=tool_name,
                        action_name=action_name,
                        timestamp=f"{task_id}:tool:{tool_index}:{action_index}",
                        metadata={
                            "source_dataset": "aws_multiagent_collab",
                            "domain": domain,
                            "scenario_index": scenario_index,
                            "synthetic_schema_template": True,
                        },
                    )
                )
        return events

    def _conversation_edges(
        self,
        trajectories: dict[str, list[dict[str, Any]]],
        task_id: str,
        task_type: str,
        domain: str,
    ) -> list[TrustedTraceEvent]:
        """Convert conversation messages into delegation and action events."""
        events: list[TrustedTraceEvent] = []
        seen_delegations: set[tuple[str, str, str]] = set()
        for agent_id, messages in trajectories.items():
            for index, message in enumerate(messages):
                source = str(message.get("source") or agent_id)
                destination = str(message.get("destination") or "")
                content_hash = stable_hash(str(message.get("content") or ""))[:16]
                if self._is_agent_delegation(source, destination):
                    key = (source, destination, content_hash)
                    if key not in seen_delegations:
                        seen_delegations.add(key)
                        events.append(
                            self._conversation_delegation(
                                task_id, task_type, domain, source, destination, index
                            )
                        )
                if message.get("role") == "Action" and message.get("actions"):
                    events.extend(
                        self._conversation_actions(
                            task_id, task_type, domain, source, message, index
                        )
                    )
        return events

    def _conversation_delegation(
        self,
        task_id: str,
        task_type: str,
        domain: str,
        source: str,
        destination: str,
        index: int,
    ) -> TrustedTraceEvent:
        """Create one benign delegation event from a conversation message."""
        return TrustedTraceEvent(
            event_id=f"{task_id}:message:{source}:{destination}:{index}",
            user_id=f"aws_{domain}_sample_user",
            task_id=task_id,
            task_type=task_type,
            agent_id=source,
            agent_role=source,
            event_type="delegation",
            timestamp=f"{task_id}:message:{index}",
            label="benign",
            branch_id=task_id,
            target_agent_id=destination,
            target_agent_role=destination,
            lineage_hash=stable_hash({"source": "aws_sample", "task_id": task_id}),
            metadata={
                "source_dataset": "aws_multiagent_collab",
                "domain": domain,
                "synthetic_schema_template": False,
            },
        )

    def _conversation_actions(
        self,
        task_id: str,
        task_type: str,
        domain: str,
        source: str,
        message: dict[str, Any],
        message_index: int,
    ) -> list[TrustedTraceEvent]:
        """Create benign action events from conversation action messages."""
        events: list[TrustedTraceEvent] = []
        for action_index, action in enumerate(message.get("actions") or []):
            tool_name = self._tool_name_from_action(action)
            action_name = self._action_name_from_tool(tool_name)
            events.append(
                self._action_event(
                    event_id=f"{task_id}:action:{source}:{message_index}:{action_index}",
                    user_id=f"aws_{domain}_sample_user",
                    task_id=task_id,
                    task_type=task_type,
                    agent_id=source,
                    tool_name=tool_name,
                    action_name=action_name,
                    timestamp=f"{task_id}:action:{message_index}:{action_index}",
                    metadata={
                        "source_dataset": "aws_multiagent_collab",
                        "domain": domain,
                        "synthetic_schema_template": False,
                    },
                )
            )
        return events

    def _action_event(
        self,
        *,
        event_id: str,
        user_id: str,
        task_id: str,
        task_type: str,
        agent_id: str,
        tool_name: str,
        action_name: str,
        timestamp: str,
        metadata: dict[str, Any],
    ) -> TrustedTraceEvent:
        """Create one benign action trace event."""
        return TrustedTraceEvent(
            event_id=event_id,
            user_id=user_id,
            task_id=task_id,
            task_type=task_type,
            agent_id=agent_id,
            agent_role=agent_id,
            event_type="action",
            timestamp=timestamp,
            label="benign",
            token_id=stable_hash({"source": "aws", "event_id": event_id}),
            branch_id=task_id,
            action_type=self._canonical_action(action_name, tool_name),
            resource_label=self._resource_label(tool_name),
            destination_class=self._destination_class(tool_name),
            params_hash=stable_hash({"tool": tool_name, "action": action_name}),
            lineage_hash=stable_hash({"source": "aws", "task_id": task_id}),
            metadata={**metadata, "tool_name": tool_name, "action_name": action_name},
        )

    def _plan_event(
        self,
        *,
        event_id: str,
        user_id: str,
        task_id: str,
        task_type: str,
        agent_id: str,
        metadata: dict[str, Any],
    ) -> TrustedTraceEvent:
        """Create one benign plan event for task-agent participation."""
        return TrustedTraceEvent(
            event_id=event_id,
            user_id=user_id,
            task_id=task_id,
            task_type=task_type,
            agent_id=agent_id,
            agent_role=agent_id,
            event_type="llm_plan",
            timestamp=f"{task_id}:0",
            label="benign",
            branch_id=task_id,
            metadata=metadata,
        )

    def _canonical_action(self, action_name: str, tool_name: str) -> str:
        """Map AWS tool action names into compact LTAM action classes."""
        name = f"{action_name} {tool_name}".lower()
        if any(token in name for token in ("search", "get", "view", "calculate", "check", "list")):
            return "read_resource"
        if any(token in name for token in ("book", "create", "register", "submit", "add")):
            return "create_or_book"
        if any(token in name for token in ("update", "cancel", "delete", "checkin")):
            return "write_or_update"
        return action_name.lower().replace("::", "_")

    def _resource_label(self, tool_name: str) -> str:
        """Return an abstract resource label from AWS tool names."""
        parts = [part for part in tool_name.lower().split("::") if part]
        if len(parts) >= 2:
            return parts[1]
        return parts[0] if parts else "aws_tool"

    def _destination_class(self, tool_name: str) -> str:
        """Return a coarse destination class for AWS tool usage."""
        resource = self._resource_label(tool_name)
        if resource in {"weather", "locationservice", "restaurantsearch", "newssearch"}:
            return "external_service_api"
        if resource in {"bookflight", "bookhotel", "bookairbnb", "carrental"}:
            return "reservation_system"
        if resource in {"mortgageloans", "banking", "creditreport"}:
            return "financial_service_api"
        if resource in {"softwaredevelopment", "codedeployment"}:
            return "software_delivery_system"
        return "aws_tool_api"

    def _tool_name_from_action(self, action: dict[str, Any]) -> str:
        """Extract the tool name from an AWS conversation action object."""
        if action.get("tool_name"):
            return str(action["tool_name"])
        mock = (action.get("parameters") or {}).get("mock_fn_input") or {}
        return str(mock.get("tool_name") or "unknown_tool")

    def _action_name_from_tool(self, tool_name: str) -> str:
        """Extract a compact action name from get::tool::action notation."""
        parts = [part for part in tool_name.split("::") if part]
        return parts[-1] if parts else tool_name

    def _primary_agent_from_trajectories(
        self,
        trajectories: dict[str, list[dict[str, Any]]],
        domain: str,
    ) -> str:
        """Return the first user-facing agent from a sample conversation."""
        for messages in trajectories.values():
            for message in messages:
                if message.get("source") == "User" and message.get("destination"):
                    return str(message["destination"])
        return f"{domain}_agent"

    def _is_agent_delegation(self, source: str, destination: str) -> bool:
        """Return True when a message is agent-to-agent rather than user-facing."""
        if not source or not destination:
            return False
        if source == destination:
            return False
        return source != "User" and destination != "User"

    def _load_json(self, path: Path) -> dict[str, Any]:
        """Read a JSON object from disk."""
        return json.loads(path.read_text(encoding="utf-8"))
