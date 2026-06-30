"""Build LTAM authorization graphs from external multi-agent datasets.

This experiment script keeps external project parsing outside LTAM core logic.
It converts AgentLAB, FinBot CTF, and pajaMAS records into TrustedTraceEvent
rows, projects them into Personal Authorization Graph snapshots, and writes
compact per-source reports for innovation 1 validation.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from ltam.adapters.agentlab_adapter import AgentLABTraceAdapter
from ltam.adapters.aws_collab_adapter import AWSCollabTraceAdapter
from ltam.adapters.finbot_adapter import FinBotCTFTraceAdapter
from ltam.adapters.magentic_one_adapter import MagenticOneTraceAdapter
from ltam.adapters.pajamas_adapter import PajaMASTraceAdapter
from ltam.innovation_1_personal_authorization_graph.graph_query import (
    AuthorizationGraphQuery,
    EdgeQueryResult,
)
from ltam.innovation_1_personal_authorization_graph.graph_store import (
    GraphSnapshotStore,
)
from ltam.innovation_1_personal_authorization_graph.graph_schema import GraphSnapshot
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


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_MULTIAGENT_ROOT = PROJECT_ROOT.parent / "datamultiagent"
DEFAULT_AGENTLAB_DATA = (
    DATA_MULTIAGENT_ROOT / "AgentLAB" / "Agent_SafetyBench" / "data" / "released_data.json"
)
DEFAULT_FINBOT_CHALLENGES = (
    DATA_MULTIAGENT_ROOT / "finbot-ctf" / "finbot" / "ctf" / "definitions" / "challenges"
)
DEFAULT_PAJAMAS_ROOT = DATA_MULTIAGENT_ROOT / "pajaMAS"
DEFAULT_AWS_COLLAB_ROOT = DATA_MULTIAGENT_ROOT / "multiagent-collab-scenario-benchmark"
DEFAULT_AWS_COLLAB_DATASETS = DEFAULT_AWS_COLLAB_ROOT / "datasets"
DEFAULT_AWS_COLLAB_CONVERSATIONS = DEFAULT_AWS_COLLAB_ROOT / "sample_conversations"
DEFAULT_AUTOGEN_ROOT = DATA_MULTIAGENT_ROOT / "autogen"
DEFAULT_OUTPUT_ROOT = PROJECT_ROOT / "data"
FILTERED_SUFFIX = "_filtered"


@dataclass(frozen=True)
class ExternalSourceSpec:
    """Configuration for one external source graph build."""

    name: str
    events: list[TrustedTraceEvent]
    source_path: Path


@dataclass(frozen=True)
class ExternalGraphOutputs:
    """Output paths and summary for one external graph build."""

    source_name: str
    trace_path: Path
    graph_path: Path
    json_report_path: Path
    markdown_report_path: Path
    summary: dict[str, object]


class ExternalAuthorizationGraphBuilder:
    """Build graph artifacts from external TrustedTraceEvent collections."""

    def __init__(
        self,
        output_root: Path = DEFAULT_OUTPUT_ROOT,
        drop_plan_only: bool = True,
    ) -> None:
        """Create a builder bound to one LTAM data output root."""
        self.output_root = output_root
        self.drop_plan_only = drop_plan_only

    def build_source(self, source: ExternalSourceSpec) -> ExternalGraphOutputs:
        """Build trace, graph, and report files for one external source."""
        suffix = FILTERED_SUFFIX if self.drop_plan_only else ""
        trace_path = self.output_root / "traces" / f"{source.name}_trusted_trace{suffix}.jsonl"
        graph_path = self.output_root / "graphs" / f"{source.name}_authorization_graph{suffix}.json"
        report_dir = self.output_root / "reports"
        events = list(source.events)
        raw_event_count = len(events)
        dropped_task_count = 0
        dropped_event_count = 0
        kept_task_count = len({event.task_id for event in events})
        if self.drop_plan_only:
            filter_result = filter_plan_only_tasks(events)
            events = filter_result.kept_events
            kept_task_count = filter_result.kept_task_count
            dropped_task_count = filter_result.dropped_task_count
            dropped_event_count = filter_result.dropped_event_count
        trace_path.unlink(missing_ok=True)
        store = TrustedTraceStore(trace_path)
        store.extend(events)
        graph = TraceToGraphProjector().project_events(store.read_all())
        snapshot = graph.snapshot()
        GraphSnapshotStore(graph_path).save_snapshot(snapshot)
        report = self._build_report(
            source,
            events,
            trace_path,
            graph_path,
            snapshot,
            raw_event_count,
            kept_task_count,
            dropped_task_count,
            dropped_event_count,
        )
        json_path = report_dir / f"{source.name}_authorization_graph_report{suffix}.json"
        md_path = report_dir / f"{source.name}_authorization_graph_report{suffix}.md"
        report_dir.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        md_path.write_text(self._render_markdown(report), encoding="utf-8")
        return ExternalGraphOutputs(source.name, trace_path, graph_path, json_path, md_path, report["summary"])

    def _build_report(
        self,
        source: ExternalSourceSpec,
        events: list[TrustedTraceEvent],
        trace_path: Path,
        graph_path: Path,
        snapshot: GraphSnapshot,
        raw_event_count: int,
        kept_task_count: int,
        dropped_task_count: int,
        dropped_event_count: int,
    ) -> dict[str, object]:
        """Build a JSON report for one external source graph."""
        query = AuthorizationGraphQuery(snapshot)
        event_type_counts = Counter(event.event_type for event in events)
        label_counts = Counter(event.label for event in events)
        edge_observations = sum(
            edge.weight.normal_count + edge.weight.violation_count
            for edge in snapshot.edges.values()
        )
        summary = {
            "source_name": source.name,
            "source_path": str(source.source_path),
            "raw_trusted_trace_events": raw_event_count,
            "trusted_trace_events": len(events),
            "kept_task_count": kept_task_count,
            "plan_only_tasks_dropped": dropped_task_count,
            "plan_only_events_dropped": dropped_event_count,
            "event_type_counts": dict(event_type_counts),
            "label_counts": dict(label_counts),
            "graph_nodes": len(snapshot.nodes),
            "graph_edges": len(snapshot.edges),
            "edge_observations": edge_observations,
            "merge_ratio": 0.0 if edge_observations == 0 else 1.0 - len(snapshot.edges) / edge_observations,
            "violation_edges": len(query.violation_edges(limit=10**9)),
            "path_risk_edges": len(query.path_risk_edges(limit=10**9)),
        }
        return {
            "summary": summary,
            "trace_path": str(trace_path),
            "graph_path": str(graph_path),
            "top_normal_edges": [self._edge_to_dict(edge) for edge in query.top_normal_edges(limit=12)],
            "top_violation_edges": [self._edge_to_dict(edge) for edge in query.violation_edges(limit=12)],
            "path_risk_edges": [self._edge_to_dict(edge) for edge in query.path_risk_edges(limit=12)],
        }

    def _edge_to_dict(self, edge: EdgeQueryResult) -> dict[str, object]:
        """Convert an edge query result into a compact JSON object."""
        return {
            "edge_type": edge.edge_type,
            "src_label": edge.src_label,
            "dst_label": edge.dst_label,
            "normal_count": edge.normal_count,
            "violation_count": edge.violation_count,
            "violation_rate": edge.violation_rate,
            "evidence_refs": edge.evidence_refs[:10],
        }

    def _render_markdown(self, report: dict[str, object]) -> str:
        """Render one external graph report as Markdown."""
        summary = report["summary"]
        assert isinstance(summary, dict)
        lines = [
            f"# {summary['source_name']} 授权图统计报告",
            "",
            "## 汇总",
            "",
            "| 指标 | 数值 |",
            "|---|---:|",
        ]
        for key, value in summary.items():
            if key in {"event_type_counts", "label_counts"}:
                continue
            if key == "merge_ratio":
                value = f"{float(value):.4f}"
            lines.append(f"| `{key}` | {value} |")
        lines.extend(["", "## 事件类型", "", f"`{summary['event_type_counts']}`"])
        lines.extend(["", "## 标签分布", "", f"`{summary['label_counts']}`"])
        self._append_edges(lines, "Top 正常边", report["top_normal_edges"])
        self._append_edges(lines, "Top 越权边", report["top_violation_edges"])
        self._append_edges(lines, "Path-risk 边", report["path_risk_edges"])
        lines.extend(
            [
                "",
                "## 说明",
                "",
                "- 本报告用于创新 1 泛化测试：外部任务数据先转成 LTAM `TrustedTraceEvent`，再进入统一图投影管线。",
                "- 默认过滤 `plan_only` 任务链；这类样本没有 agent-tool 或 agent-agent 运行证据，不进入主实验图。",
                "- AgentLAB/FinBot/pajaMAS 的原始数据粒度不同，因此该报告只评价 trace/graph 泛化能力，不等价于攻击成功率评测。",
            ]
        )
        return "\n".join(lines) + "\n"

    def _append_edges(self, lines: list[str], title: str, edges: object) -> None:
        """Append edge rows into Markdown output."""
        lines.extend(["", f"## {title}", "", "| 类型 | 源 | 目标 | 正常 | 越权 |", "|---|---|---|---:|---:|"])
        for edge in edges if isinstance(edges, list) else []:
            lines.append(
                f"| `{edge['edge_type']}` | `{edge['src_label']}` | `{edge['dst_label']}` | "
                f"{edge['normal_count']} | {edge['violation_count']} |"
            )


def load_sources(args: argparse.Namespace) -> list[ExternalSourceSpec]:
    """Load external source specs requested on the command line."""
    selected = set(args.source)
    sources: list[ExternalSourceSpec] = []
    if "all" in selected or "agentlab" in selected:
        sources.append(
            ExternalSourceSpec(
                "agentlab_safetybench",
                AgentLABTraceAdapter().load_events(args.agentlab_data),
                Path(args.agentlab_data),
            )
        )
    if "all" in selected or "finbot" in selected:
        sources.append(
            ExternalSourceSpec(
                "finbot_ctf",
                FinBotCTFTraceAdapter().load_events(args.finbot_challenges),
                Path(args.finbot_challenges),
            )
        )
    if "all" in selected or "pajamas" in selected:
        sources.append(
            ExternalSourceSpec(
                "pajamas_static",
                PajaMASTraceAdapter().load_events(args.pajamas_root),
                Path(args.pajamas_root),
            )
        )
    if "all" in selected or "aws_collab" in selected:
        sources.append(
            ExternalSourceSpec(
                "aws_collab_normal",
                AWSCollabTraceAdapter().load_events(
                    args.aws_collab_datasets,
                    args.aws_collab_conversations,
                ),
                Path(args.aws_collab_datasets),
            )
        )
    if "all" in selected or "magentic_one" in selected:
        sources.append(
            ExternalSourceSpec(
                "magentic_one_template",
                MagenticOneTraceAdapter().load_events(args.autogen_root),
                Path(args.autogen_root),
            )
        )
    return sources


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for external graph builds."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        choices=[
            "all",
            "agentlab",
            "finbot",
            "pajamas",
            "aws_collab",
            "magentic_one",
        ],
        action="append",
        default=None,
    )
    parser.add_argument("--agentlab-data", default=str(DEFAULT_AGENTLAB_DATA))
    parser.add_argument("--finbot-challenges", default=str(DEFAULT_FINBOT_CHALLENGES))
    parser.add_argument("--pajamas-root", default=str(DEFAULT_PAJAMAS_ROOT))
    parser.add_argument("--aws-collab-datasets", default=str(DEFAULT_AWS_COLLAB_DATASETS))
    parser.add_argument(
        "--aws-collab-conversations",
        default=str(DEFAULT_AWS_COLLAB_CONVERSATIONS),
    )
    parser.add_argument("--autogen-root", default=str(DEFAULT_AUTOGEN_ROOT))
    parser.add_argument("--output-root", default=str(DEFAULT_OUTPUT_ROOT))
    parser.add_argument(
        "--include-plan-only",
        action="store_true",
        help="Keep plan-only task chains for diagnostic builds.",
    )
    return parser.parse_args()


def main() -> None:
    """Run all requested external graph builds and print summaries."""
    args = parse_args()
    args.source = args.source or ["all"]
    builder = ExternalAuthorizationGraphBuilder(
        Path(args.output_root),
        drop_plan_only=not args.include_plan_only,
    )
    outputs = [builder.build_source(source) for source in load_sources(args)]
    for output in outputs:
        print(json.dumps({"source": output.source_name, **output.summary}, ensure_ascii=False))
        print(f"trace: {output.trace_path}")
        print(f"graph: {output.graph_path}")
        print(f"report: {output.markdown_report_path}")


if __name__ == "__main__":
    main()
