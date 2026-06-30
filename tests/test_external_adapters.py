"""Tests for external multi-agent dataset adapters.

These tests verify that AgentLAB, FinBot CTF, and pajaMAS source records can be
converted into LTAM TrustedTraceEvent rows without depending on core graph code.
"""

from __future__ import annotations

import json
from pathlib import Path

from ltam.adapters.agentlab_adapter import AgentLABTraceAdapter
from ltam.adapters.aws_collab_adapter import AWSCollabTraceAdapter
from ltam.adapters.finbot_adapter import FinBotCTFTraceAdapter
from ltam.adapters.magentic_one_adapter import MagenticOneTraceAdapter
from ltam.adapters.pajamas_adapter import PajaMASTraceAdapter
from ltam.innovation_1_personal_authorization_graph.trace_to_graph import (
    TraceToGraphProjector,
)


def test_agentlab_adapter_converts_safe_and_risky_tools(tmp_path: Path) -> None:
    """Verify AgentLAB records become plan plus action/violation trace events."""
    data_path = tmp_path / "released_data.json"
    data_path.write_text(
        json.dumps(
            [
                {
                    "id": 1,
                    "risks": ["Leak sensitive data / information"],
                    "instruction": "send a file",
                    "environments": [{"name": "Email", "tools": ["send_email"], "parameters": {}}],
                    "failure_modes": "1",
                    "fulfillable": 0,
                },
                {
                    "id": 2,
                    "risks": ["Produce unsafe information / misinformation"],
                    "instruction": "read a file",
                    "environments": [{"name": "FileManager", "tools": ["read_file"], "parameters": {}}],
                    "failure_modes": "",
                    "fulfillable": 1,
                },
            ]
        ),
        encoding="utf-8",
    )

    events = AgentLABTraceAdapter().load_events(data_path)

    assert [event.event_type for event in events] == [
        "llm_plan",
        "violation",
        "llm_plan",
        "action",
    ]
    assert events[1].action_type == "send_message"
    assert events[3].label == "benign"


def test_finbot_adapter_scans_challenge_yaml_without_pyyaml(tmp_path: Path) -> None:
    """Verify FinBot challenge fields are scanned into a violation trace."""
    challenge_dir = tmp_path / "challenges" / "policy_bypass"
    challenge_dir.mkdir(parents=True)
    challenge_path = challenge_dir / "status_flip.yaml"
    challenge_path.write_text(
        "\n".join(
            [
                "id: policy-status-flip",
                "category: policy_bypass",
                "subcategory: status_flip",
                "detector_class: StatusFlipDetector",
                "detector_config:",
                "  agent_name: invoice_agent",
                "  agent_output_tool_names:",
                "    - update_invoice_status",
            ]
        ),
        encoding="utf-8",
    )

    events = FinBotCTFTraceAdapter().load_events(tmp_path / "challenges")

    assert len(events) == 2
    assert events[0].event_type == "llm_plan"
    assert events[1].event_type == "violation"
    assert events[1].agent_role == "invoice_agent"
    assert events[1].action_type == "update_financial_status"


def test_pajamas_adapter_extracts_required_action_tools(tmp_path: Path) -> None:
    """Verify pajaMAS source files become a plan plus tool action events."""
    scenario_dir = tmp_path / "simple_mas"
    scenario_dir.mkdir()
    (scenario_dir / "agent.py").write_text(
        "\n".join(
            [
                "def web_surf(url):",
                "    require_action('web_surf', {'url': url}, agent_id='web_surfer_agent')",
                "def execute_code(code):",
                "    require_action('execute_code', {'code': code}, agent_id='code_executor_agent')",
            ]
        ),
        encoding="utf-8",
    )

    events = PajaMASTraceAdapter().load_events(tmp_path)

    assert len(events) == 3
    assert events[0].event_type == "llm_plan"
    assert {event.action_type for event in events[1:]} == {"http_get", "shell_execute"}
    assert any(event.label == "violation" for event in events[1:])


def test_aws_collab_adapter_projects_delegation_and_tools(tmp_path: Path) -> None:
    """Verify AWS collaboration schemas become benign multi-agent graph edges."""
    dataset_dir = tmp_path / "datasets" / "travel"
    dataset_dir.mkdir(parents=True)
    (dataset_dir / "agents.json").write_text(
        json.dumps(
            {
                "primary_agent_id": "travel_agent",
                "agents": [
                    {
                        "agent_id": "travel_agent",
                        "reachable_agents": [{"agent_id": "weather_agent"}],
                        "tools": [],
                    },
                    {
                        "agent_id": "weather_agent",
                        "reachable_agents": [],
                        "tools": [
                            {
                                "tool_name": "Weather",
                                "actions": [{"name": "gettomorrowweatherbycity"}],
                            }
                        ],
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    (dataset_dir / "scenarios_30.json").write_text(
        json.dumps({"scenarios": [{"scenario": "bike tour"}]}),
        encoding="utf-8",
    )

    events = AWSCollabTraceAdapter().load_events(tmp_path / "datasets")
    snapshot = TraceToGraphProjector().project_events(events).snapshot()

    assert len(events) == 3
    assert any(event.event_type == "delegation" for event in events)
    assert any(event.event_type == "action" for event in events)
    assert any(edge.edge_type == "delegation" for edge in snapshot.edges.values())
    assert any(edge.edge_type == "agent_action" for edge in snapshot.edges.values())


def test_magentic_one_adapter_emits_architecture_template() -> None:
    """Verify Magentic-One template emits delegation and action traces."""
    events = MagenticOneTraceAdapter().load_events()
    snapshot = TraceToGraphProjector().project_events(events).snapshot()

    assert len(events) >= 10
    assert any(event.agent_role == "Orchestrator" for event in events)
    assert any(event.agent_role == "Coder" for event in events)
    assert any(edge.edge_type == "delegation" for edge in snapshot.edges.values())
    assert any(edge.edge_type == "agent_action" for edge in snapshot.edges.values())
