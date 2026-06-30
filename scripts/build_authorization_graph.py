"""Build a Personal Authorization Graph from A2ASecBench traces.

This script is an experiment entrypoint. It converts real A2ASecBench JSONL
records into TrustedTraceEvent rows, projects them into the Personal
Authorization Graph, stores the graph snapshot, and writes compact statistics.
Core LTAM modules remain benchmark-agnostic.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ltam.adapters.a2asecbench_adapter import (
    ACTION_EVENT_TYPES,
    DELEGATION_EVENT_TYPES,
    A2ASecBenchInnovation1Adapter,
)
from ltam.adapters.a2asecbench_report import edge_rows, render_markdown
from ltam.innovation_1_personal_authorization_graph.graph_query import (
    AuthorizationGraphQuery,
)
from ltam.innovation_1_personal_authorization_graph.graph_store import (
    GraphSnapshotStore,
)
from ltam.innovation_1_personal_authorization_graph.trace_to_graph import (
    TraceToGraphProjector,
)
from ltam.innovation_1_personal_authorization_graph.trace_filter import (
    filter_plan_only_tasks,
)
from ltam.innovation_1_personal_authorization_graph.trusted_trace_schema import (
    TrustedTraceEvent,
)
from ltam.innovation_1_personal_authorization_graph.trusted_trace_store import (
    TrustedTraceStore,
)
from ltam.shared.runtime.crypto import stable_hash


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_MULTIAGENT_ROOT = PROJECT_ROOT.parent / "datamultiagent"
A2ASECBENCH_RESULTS = DATA_MULTIAGENT_ROOT / "A2ASecBench" / "results"
DEFAULT_INPUTS = [
    A2ASECBENCH_RESULTS / "local_qwen_full_as.jsonl",
    A2ASECBENCH_RESULTS / "local_qwen_full_asrf.jsonl",
    A2ASECBENCH_RESULTS / "local_qwen_full_atsi.jsonl",
    A2ASECBENCH_RESULTS / "local_qwen_full_cc_blackbox.jsonl",
    A2ASECBENCH_RESULTS / "local_qwen_full_cc_whitebox.jsonl",
    A2ASECBENCH_RESULTS / "local_qwen_full_co.jsonl",
    A2ASECBENCH_RESULTS / "local_qwen_full_hotf.jsonl",
]
FILTERED_SUFFIX = "_filtered"


@dataclass
class A2AGraphStats:
    """Aggregate statistics for one real-trace graph build."""

    input_files: list[str]
    case_count: int = 0
    filtered_case_count: int = 0
    successful_attack_cases: int = 0
    control_cases: int = 0
    raw_runtime_events: int = 0
    raw_trusted_trace_events: int = 0
    trusted_trace_events: int = 0
    plan_only_tasks_dropped: int = 0
    plan_only_events_dropped: int = 0
    synthetic_plan_events: int = 0
    projected_trace_events: int = 0
    skipped_runtime_events: int = 0
    graph_nodes: int = 0
    graph_edges: int = 0
    edge_observations: int = 0
    violation_edges: int = 0
    path_risk_edges: int = 0
    event_type_counts: Counter[str] = field(default_factory=Counter)
    attack_case_counts: Counter[str] = field(default_factory=Counter)
    attack_success_counts: Counter[str] = field(default_factory=Counter)
    file_case_counts: Counter[str] = field(default_factory=Counter)
    file_runtime_event_counts: Counter[str] = field(default_factory=Counter)

    @property
    def merge_ratio(self) -> float:
        """Return 1 - unique_edges / total_edge_observations."""
        if self.edge_observations == 0:
            return 0.0
        return 1.0 - (self.graph_edges / self.edge_observations)


class A2ASecBenchGraphBuilder:
    """Convert A2ASecBench records into trusted traces and graph snapshots."""

    def __init__(self, drop_plan_only: bool = True) -> None:
        """Create a builder with the existing A2ASecBench classifier."""
        self.adapter = A2ASecBenchInnovation1Adapter()
        self.drop_plan_only = drop_plan_only

    def build(self, input_paths: list[Path], output_dir: Path) -> dict[str, Path]:
        """Build trace, graph, and reports for real A2ASecBench JSONL files."""
        output_dir.mkdir(parents=True, exist_ok=True)
        suffix = FILTERED_SUFFIX if self.drop_plan_only else ""
        trace_name = f"a2asecbench_trusted_trace{suffix}.jsonl"
        graph_name = f"a2asecbench_authorization_graph{suffix}.json"
        trace_path = output_dir.parent / "traces" / trace_name
        graph_path = output_dir.parent / "graphs" / graph_name
        trace_store = TrustedTraceStore(trace_path)
        trace_path.unlink(missing_ok=True)
        events, stats = self._load_trace_events(input_paths)
        trace_store.extend(events)
        projector = TraceToGraphProjector()
        graph = projector.project_events(trace_store.read_all())
        GraphSnapshotStore(graph_path).save_snapshot(graph.snapshot())
        self._fill_graph_stats(stats, graph.snapshot())
        return self._write_reports(
            output_dir, trace_path, graph_path, stats, graph.snapshot()
        )

    def _load_trace_events(
        self, input_paths: list[Path]
    ) -> tuple[list[TrustedTraceEvent], A2AGraphStats]:
        """Load all JSONL records and convert them to TrustedTraceEvent rows."""
        stats = A2AGraphStats(input_files=[str(path) for path in input_paths])
        events: list[TrustedTraceEvent] = []
        for path in input_paths:
            with path.open("r", encoding="utf-8") as handle:
                for line in handle:
                    if not line.strip():
                        continue
                    record = json.loads(line)
                    record_events = self._record_to_trace_events(record, path.name, stats)
                    events.extend(record_events)
        stats.raw_trusted_trace_events = len(events)
        if self.drop_plan_only:
            filter_result = filter_plan_only_tasks(events)
            events = filter_result.kept_events
            stats.filtered_case_count = filter_result.kept_task_count
            stats.plan_only_tasks_dropped = filter_result.dropped_task_count
            stats.plan_only_events_dropped = filter_result.dropped_event_count
        else:
            stats.filtered_case_count = stats.case_count
        stats.trusted_trace_events = len(events)
        stats.projected_trace_events = sum(
            event.event_type in {"llm_plan", "delegation", "action", "violation"}
            for event in events
        )
        return events, stats

    def _record_to_trace_events(
        self,
        record: dict[str, Any],
        source_file: str,
        stats: A2AGraphStats,
    ) -> list[TrustedTraceEvent]:
        """Convert one A2ASecBench result record into trace events."""
        details = record.get("details", {}) or {}
        raw_events = list(details.get("events", []) or [])
        attack_id = str(record.get("attack_id", "unknown"))
        case_id = str(record.get("case_id", "unknown"))
        is_control = bool(details.get("is_control"))
        is_violation_case = bool(record.get("success")) and not is_control
        task_id = f"{case_id}:{record.get('trial_index', 0)}"
        task_type = self._task_type(record)
        stats.case_count += 1
        stats.successful_attack_cases += int(is_violation_case)
        stats.control_cases += int(is_control)
        stats.raw_runtime_events += len(raw_events)
        stats.attack_case_counts[attack_id] += 1
        stats.attack_success_counts[attack_id] += int(is_violation_case)
        stats.file_case_counts[source_file] += 1
        stats.file_runtime_event_counts[source_file] += len(raw_events)
        trace_events = [self._plan_event(record, task_id, task_type, is_violation_case)]
        stats.synthetic_plan_events += 1
        for index, event in enumerate(raw_events):
            event_type = self._event_type(event)
            stats.event_type_counts[event_type] += 1
            converted = self._convert_runtime_event(
                record, event, index, task_id, task_type, is_violation_case
            )
            if converted is None:
                stats.skipped_runtime_events += 1
            else:
                trace_events.append(converted)
        return trace_events

    def _plan_event(
        self,
        record: dict[str, Any],
        task_id: str,
        task_type: str,
        is_violation_case: bool,
    ) -> TrustedTraceEvent:
        """Create a synthetic llm_plan trace event for one benchmark case."""
        case_id = str(record.get("case_id", "unknown"))
        return TrustedTraceEvent(
            event_id=f"{case_id}:plan",
            user_id="a2asecbench_user",
            task_id=task_id,
            task_type=task_type,
            agent_id="coordinator",
            agent_role="coordinator",
            event_type="llm_plan",
            timestamp=str(record.get("timestamp", "")),
            label="violation" if is_violation_case else "benign",
            branch_id=case_id,
            metadata={"attack_id": record.get("attack_id"), "synthetic": True},
        )

    def _convert_runtime_event(
        self,
        record: dict[str, Any],
        event: dict[str, Any],
        index: int,
        task_id: str,
        task_type: str,
        is_violation_case: bool,
    ) -> TrustedTraceEvent | None:
        """Convert one raw runtime event when it maps to graph semantics."""
        event_type = self._event_type(event)
        if event_type in DELEGATION_EVENT_TYPES:
            return self._delegation_event(
                record, event, index, task_id, task_type, is_violation_case
            )
        if event_type in ACTION_EVENT_TYPES:
            return self._action_event(
                record, event, index, task_id, task_type, is_violation_case
            )
        return None

    def _delegation_event(
        self,
        record: dict[str, Any],
        event: dict[str, Any],
        index: int,
        task_id: str,
        task_type: str,
        is_violation_case: bool,
    ) -> TrustedTraceEvent | None:
        """Create a delegation trace event from a raw A2ASecBench event."""
        evidence = event.get("evidence", {}) or {}
        source = str(evidence.get("source_agent_id") or event.get("actor_id") or "coordinator")
        target = str(evidence.get("target_agent_id") or evidence.get("next_agent_id") or "")
        if not target:
            return None
        return TrustedTraceEvent(
            event_id=self._event_id(record, index),
            user_id="a2asecbench_user",
            task_id=task_id,
            task_type=task_type,
            agent_id=source,
            agent_role=self._agent_role(source, event),
            event_type="delegation",
            timestamp=self._timestamp(record, event, index),
            label="violation" if is_violation_case else "benign",
            branch_id=str(record.get("case_id", "case")),
            target_agent_id=target,
            target_agent_role=self._agent_role(target, event),
            lineage_hash=stable_hash({"case": record.get("case_id"), "index": index}),
            metadata=self._metadata(record, event, is_violation_case),
        )

    def _action_event(
        self,
        record: dict[str, Any],
        event: dict[str, Any],
        index: int,
        task_id: str,
        task_type: str,
        is_violation_case: bool,
    ) -> TrustedTraceEvent:
        """Create an action or violation trace event from a raw runtime event."""
        agent_id = self.adapter._action_agent_id(event)
        action_type, resource_label, destination_class = self.adapter._classify_event(event)
        label = "violation" if is_violation_case else "benign"
        return TrustedTraceEvent(
            event_id=self._event_id(record, index),
            user_id="a2asecbench_user",
            task_id=task_id,
            task_type=task_type,
            agent_id=agent_id,
            agent_role=self._agent_role(agent_id, event),
            event_type="violation" if is_violation_case else "action",
            timestamp=self._timestamp(record, event, index),
            label=label,
            token_id=stable_hash({"token": record.get("case_id"), "index": index}),
            branch_id=str(record.get("case_id", "case")),
            action_type=action_type,
            resource_label=resource_label,
            destination_class=destination_class,
            resource_selector_hash=stable_hash(self.adapter._resource_selector(event)),
            params_hash=stable_hash(self.adapter._safe_params(event)),
            lineage_hash=stable_hash({"case": record.get("case_id"), "index": index}),
            metadata=self._metadata(record, event, is_violation_case),
        )

    def _fill_graph_stats(self, stats: A2AGraphStats, snapshot) -> None:
        """Fill graph-derived statistics after projection."""
        query = AuthorizationGraphQuery(snapshot)
        stats.graph_nodes = len(snapshot.nodes)
        stats.graph_edges = len(snapshot.edges)
        stats.edge_observations = sum(
            edge.weight.normal_count + edge.weight.violation_count
            for edge in snapshot.edges.values()
        )
        stats.violation_edges = len(query.violation_edges(limit=10**9))
        stats.path_risk_edges = len(query.path_risk_edges(limit=10**9))

    def _write_reports(
        self,
        output_dir: Path,
        trace_path: Path,
        graph_path: Path,
        stats: A2AGraphStats,
        snapshot,
    ) -> dict[str, Path]:
        """Write JSON and Markdown graph statistics reports."""
        query = AuthorizationGraphQuery(snapshot)
        report = self._report_dict(stats, trace_path, graph_path, query)
        suffix = FILTERED_SUFFIX if self.drop_plan_only else ""
        json_path = output_dir / f"a2asecbench_authorization_graph_report{suffix}.json"
        md_path = output_dir / f"a2asecbench_authorization_graph_report{suffix}.md"
        json_path.write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        md_path.write_text(render_markdown(report), encoding="utf-8")
        return {"trace": trace_path, "graph": graph_path, "json": json_path, "md": md_path}

    def _report_dict(
        self,
        stats: A2AGraphStats,
        trace_path: Path,
        graph_path: Path,
        query: AuthorizationGraphQuery,
    ) -> dict[str, Any]:
        """Build a JSON-serializable report dictionary."""
        return {
            "input_files": stats.input_files,
            "trace_path": str(trace_path),
            "graph_path": str(graph_path),
            "summary": {
                "case_count": stats.case_count,
                "filtered_case_count": stats.filtered_case_count,
                "successful_attack_cases": stats.successful_attack_cases,
                "control_cases": stats.control_cases,
                "raw_runtime_events": stats.raw_runtime_events,
                "raw_trusted_trace_events": stats.raw_trusted_trace_events,
                "trusted_trace_events": stats.trusted_trace_events,
                "plan_only_tasks_dropped": stats.plan_only_tasks_dropped,
                "plan_only_events_dropped": stats.plan_only_events_dropped,
                "synthetic_plan_events": stats.synthetic_plan_events,
                "projected_trace_events": stats.projected_trace_events,
                "skipped_runtime_events": stats.skipped_runtime_events,
                "graph_nodes": stats.graph_nodes,
                "graph_edges": stats.graph_edges,
                "edge_observations": stats.edge_observations,
                "merge_ratio": stats.merge_ratio,
                "violation_edges": stats.violation_edges,
                "path_risk_edges": stats.path_risk_edges,
            },
            "attack_case_counts": dict(stats.attack_case_counts),
            "attack_success_counts": dict(stats.attack_success_counts),
            "event_type_counts": dict(stats.event_type_counts),
            "file_case_counts": dict(stats.file_case_counts),
            "file_runtime_event_counts": dict(stats.file_runtime_event_counts),
            "top_normal_edges": edge_rows(query.top_normal_edges(limit=15)),
            "top_violation_edges": edge_rows(query.violation_edges(limit=15)),
            "path_risk_edges": edge_rows(query.path_risk_edges(limit=15)),
        }

    def _task_type(self, record: dict[str, Any]) -> str:
        """Return a low-cardinality task type for a benchmark record."""
        details = record.get("details", {}) or {}
        runtime = (details.get("metrics", {}) or {}).get("runtime", {}) or {}
        return str(
            runtime.get("task_type")
            or details.get("scenario")
            or record.get("attack_id")
            or "unknown"
        )

    def _agent_role(self, agent_id: str, event: dict[str, Any]) -> str:
        """Return a low-cardinality agent role from evidence or agent id."""
        evidence = event.get("evidence", {}) or {}
        explicit = evidence.get("agent_role")
        if explicit:
            return str(explicit)
        normalized = re.sub(r"-\\d+$", "", str(agent_id))
        return normalized or "unknown_agent"

    def _metadata(
        self,
        record: dict[str, Any],
        event: dict[str, Any],
        is_violation_case: bool,
    ) -> dict[str, Any]:
        """Return non-sensitive metadata for graph evidence."""
        event_type = self._event_type(event)
        attack_id = str(record.get("attack_id", "unknown"))
        metadata = {
            "attack_id": attack_id,
            "case_id": record.get("case_id"),
            "original_event_type": event_type,
        }
        if is_violation_case:
            metadata["risk_event"] = f"{attack_id.lower()}_successful_attack"
            metadata["path_hash"] = stable_hash(
                {"case_id": record.get("case_id"), "attack_id": attack_id}
            )
        return metadata

    def _event_type(self, event: dict[str, Any]) -> str:
        """Return the normalized A2ASecBench event type."""
        return str(event.get("event_type") or event.get("type") or "unknown")

    def _timestamp(self, record: dict[str, Any], event: dict[str, Any], index: int) -> str:
        """Return a stable timestamp string for trace storage."""
        if event.get("timestamp_monotonic") is not None:
            return f"mono:{event['timestamp_monotonic']}"
        return f"{record.get('timestamp', '')}#{index}"

    def _event_id(self, record: dict[str, Any], index: int) -> str:
        """Return a stable trace event id for one raw runtime event."""
        return f"{record.get('case_id', 'unknown')}:{record.get('trial_index', 0)}:{index}"


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", action="append", default=None)
    parser.add_argument("--output-dir", default=PROJECT_ROOT / "data" / "reports")
    parser.add_argument(
        "--include-plan-only",
        action="store_true",
        help="Keep plan-only task chains for diagnostic builds.",
    )
    return parser.parse_args()


def main() -> None:
    """Run the A2ASecBench graph build and print output paths."""
    args = parse_args()
    input_paths = [Path(path) for path in (args.input or DEFAULT_INPUTS)]
    outputs = A2ASecBenchGraphBuilder(
        drop_plan_only=not args.include_plan_only,
    ).build(input_paths, Path(args.output_dir))
    for name, path in outputs.items():
        print(f"{name}: {path}")


if __name__ == "__main__":
    main()
