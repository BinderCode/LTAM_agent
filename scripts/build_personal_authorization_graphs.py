"""Build user-scoped LTAM personal authorization graphs.

This script creates independent graph snapshots for real tau-bench users and
synthetic A2ASecBench personas. A personal graph is built by filtering trace
events by user/profile first, then projecting those events into the normal
authorization graph schema; user_id is therefore graph scope, not a node key.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path
from typing import Iterable

from ltam.adapters.taubench_adapter import TauBenchTraceAdapter
from ltam.innovation_1_personal_authorization_graph.graph_query import (
    AuthorizationGraphQuery,
)
from ltam.innovation_1_personal_authorization_graph.graph_schema import GraphSnapshot
from ltam.innovation_1_personal_authorization_graph.graph_store import (
    GraphSnapshotStore,
)
from ltam.innovation_1_personal_authorization_graph.trace_to_graph import (
    TraceToGraphProjector,
)
from ltam.innovation_1_personal_authorization_graph.trusted_trace_schema import (
    TrustedTraceEvent,
)
from ltam.innovation_1_personal_authorization_graph.trusted_trace_store import (
    TrustedTraceStore,
)
from ltam.shared.runtime.crypto import stable_hash
from ltam.visualization.cytoscape_renderer import CytoscapeGraphRenderer
from ltam.visualization.graph_export import GraphExporter


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_MULTIAGENT_ROOT = PROJECT_ROOT.parent / "datamultiagent"
DEFAULT_TAU_HISTORICAL = DATA_MULTIAGENT_ROOT / "tau-bench" / "historical_trajectories"
DEFAULT_A2A_TRACE = PROJECT_ROOT / "data" / "traces" / "a2asecbench_trusted_trace_filtered.jsonl"
DEFAULT_REPORT_DIR = PROJECT_ROOT / "data" / "reports"
DEFAULT_FIGURE_DIR = DEFAULT_REPORT_DIR / "figures"
DEFAULT_PERSONAL_GRAPH_DIR = PROJECT_ROOT / "data" / "graphs" / "personal"
DEFAULT_PERSONAL_TRACE_DIR = PROJECT_ROOT / "data" / "traces" / "personal"

SYNTHETIC_PERSONAS = (
    "synthetic:strict_approver",
    "synthetic:normal_office_user",
    "synthetic:finance_power_user",
    "synthetic:developer_user",
    "synthetic:read_only_auditor",
)


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tau-root", type=Path, default=DEFAULT_TAU_HISTORICAL)
    parser.add_argument("--a2a-trace", type=Path, default=DEFAULT_A2A_TRACE)
    parser.add_argument("--graph-dir", type=Path, default=DEFAULT_PERSONAL_GRAPH_DIR)
    parser.add_argument("--trace-dir", type=Path, default=DEFAULT_PERSONAL_TRACE_DIR)
    parser.add_argument("--figure-dir", type=Path, default=DEFAULT_FIGURE_DIR)
    parser.add_argument("--report-dir", type=Path, default=DEFAULT_REPORT_DIR)
    parser.add_argument("--render-top-users", type=int, default=8)
    parser.add_argument("--max-edges", type=int, default=160)
    parser.add_argument(
        "--skip-a2a",
        action="store_true",
        help="Only build real tau-bench user graphs.",
    )
    return parser.parse_args()


def group_events_by_user(
    events: Iterable[TrustedTraceEvent],
) -> dict[str, list[TrustedTraceEvent]]:
    """Group TrustedTraceEvent rows by their user_id field."""
    grouped: dict[str, list[TrustedTraceEvent]] = defaultdict(list)
    for event in events:
        grouped[event.user_id].append(event)
    return dict(grouped)


def build_graph_from_events(events: list[TrustedTraceEvent]) -> GraphSnapshot:
    """Project a list of trace events into one graph snapshot."""
    graph = TraceToGraphProjector().project_events(events)
    return graph.snapshot()


def write_trace(events: list[TrustedTraceEvent], path: Path) -> Path:
    """Write a scoped trace table and return the path."""
    path.unlink(missing_ok=True)
    store = TrustedTraceStore(path)
    store.extend(events)
    return path


def save_graph(snapshot: GraphSnapshot, path: Path) -> Path:
    """Persist one graph snapshot and return the path."""
    return GraphSnapshotStore(path).save_snapshot(snapshot)


def render_graph(
    snapshot: GraphSnapshot,
    figure_dir: Path,
    stem: str,
    title: str,
    max_edges: int,
) -> Path:
    """Render one graph snapshot to an interactive HTML file."""
    display_graph = GraphExporter(snapshot).export(max_edges=max_edges, mode="mixed")
    path = figure_dir / f"{stem}_mixed_interactive.html"
    CytoscapeGraphRenderer().write_html(display_graph, path, title=title)
    return path


def graph_summary(
    user_id: str,
    events: list[TrustedTraceEvent],
    snapshot: GraphSnapshot,
    trace_path: Path,
    graph_path: Path,
    figure_path: Path | None,
) -> dict[str, object]:
    """Return compact summary metrics for one personal graph."""
    query = AuthorizationGraphQuery(snapshot)
    edge_observations = sum(
        edge.weight.normal_count + edge.weight.violation_count
        for edge in snapshot.edges.values()
    )
    return {
        "user_id": user_id,
        "task_count": len({event.task_id for event in events}),
        "event_count": len(events),
        "label_counts": dict(Counter(event.label for event in events)),
        "graph_nodes": len(snapshot.nodes),
        "graph_edges": len(snapshot.edges),
        "edge_observations": edge_observations,
        "violation_edges": len(query.violation_edges(limit=10**9)),
        "path_risk_edges": len(query.path_risk_edges(limit=10**9)),
        "trace_path": str(trace_path),
        "graph_path": str(graph_path),
        "figure_path": str(figure_path) if figure_path else "",
    }


def synthetic_persona_for(task_id: str) -> str:
    """Return a stable synthetic persona for one A2ASecBench task id."""
    index = int(stable_hash({"dataset": "A2ASecBench", "task_id": task_id})[:8], 16)
    return SYNTHETIC_PERSONAS[index % len(SYNTHETIC_PERSONAS)]


def load_a2a_persona_events(trace_path: Path) -> dict[str, list[TrustedTraceEvent]]:
    """Load A2ASecBench trace events and repartition them by synthetic persona."""
    grouped: dict[str, list[TrustedTraceEvent]] = defaultdict(list)
    for event in TrustedTraceStore(trace_path).read_all():
        persona = synthetic_persona_for(event.task_id)
        grouped[persona].append(replace(event, user_id=persona))
    return dict(grouped)


def build_scoped_graphs(
    grouped: dict[str, list[TrustedTraceEvent]],
    *,
    source_name: str,
    graph_dir: Path,
    trace_dir: Path,
    figure_dir: Path,
    render_users: set[str],
    max_edges: int,
) -> list[dict[str, object]]:
    """Build graph artifacts for every user/profile in a grouped event map."""
    rows: list[dict[str, object]] = []
    for user_id, events in sorted(grouped.items()):
        slug = safe_slug(user_id)
        trace_path = trace_dir / source_name / f"{slug}_trusted_trace.jsonl"
        graph_path = graph_dir / source_name / f"{slug}_authorization_graph.json"
        write_trace(events, trace_path)
        snapshot = build_graph_from_events(events)
        save_graph(snapshot, graph_path)
        figure_path = None
        if user_id in render_users:
            stem = f"personal_{source_name}_{slug}"
            title = f"Personal Authorization Graph - {source_name} - {user_id}"
            figure_path = render_graph(snapshot, figure_dir, stem, title, max_edges)
        rows.append(graph_summary(user_id, events, snapshot, trace_path, graph_path, figure_path))
    return rows


def top_users_by_event_count(
    grouped: dict[str, list[TrustedTraceEvent]],
    limit: int,
) -> set[str]:
    """Return the top users by trace event count."""
    ranked = sorted(grouped.items(), key=lambda item: len(item[1]), reverse=True)
    return {user_id for user_id, _ in ranked[: max(limit, 0)]}


def safe_slug(value: str) -> str:
    """Return a filesystem-safe slug for a user or persona id."""
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", value).strip("_") or "unknown"


def write_report(report: dict[str, object], report_dir: Path) -> tuple[Path, Path]:
    """Write personal graph summary as JSON and Markdown."""
    report_dir.mkdir(parents=True, exist_ok=True)
    json_path = report_dir / "personal_authorization_graph_summary.json"
    md_path = report_dir / "personal_authorization_graph_summary.md"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(render_markdown(report), encoding="utf-8")
    return json_path, md_path


def render_markdown(report: dict[str, object]) -> str:
    """Render a Markdown summary for generated personal graphs."""
    lines = [
        "# 个人授权图生成报告",
        "",
        "## 汇总",
        "",
        "| 来源 | 用户/画像数 | 事件数 | 任务数 | 已渲染 HTML |",
        "|---|---:|---:|---:|---:|",
    ]
    for source in report["sources"]:
        lines.append(
            f"| `{source['source_name']}` | {source['profile_count']} | "
            f"{source['event_count']} | {source['task_count']} | {source['rendered_count']} |"
        )
    lines.extend(["", "## 已渲染的交互式个人图", ""])
    lines.append("| 来源 | 用户/画像 | 任务数 | 边数 | HTML |")
    lines.append("|---|---|---:|---:|---|")
    for row in rendered_rows(report):
        lines.append(
            f"| `{row['source_name']}` | `{row['user_id']}` | {row['task_count']} | "
            f"{row['graph_edges']} | `{row['figure_path']}` |"
        )
    lines.extend(["", "## 说明", ""])
    lines.append("- `tau-bench` 使用真实 `user_id`，适合观察真实个人正常授权路径。")
    lines.append("- `A2ASecBench` 没有真实用户，使用 5 个合成画像按 task_id 哈希切分。")
    lines.append("- 个人图是先按用户/画像过滤 trace，再建图；`user_id` 不进入节点 key。")
    return "\n".join(lines) + "\n"


def rendered_rows(report: dict[str, object]) -> list[dict[str, object]]:
    """Return rows that have rendered figure paths."""
    rows: list[dict[str, object]] = []
    for source in report["sources"]:
        for row in source["graphs"]:
            if row.get("figure_path"):
                rows.append({"source_name": source["source_name"], **row})
    return rows


def source_summary(source_name: str, rows: list[dict[str, object]]) -> dict[str, object]:
    """Return source-level summary from per-user graph rows."""
    return {
        "source_name": source_name,
        "profile_count": len(rows),
        "event_count": sum(int(row["event_count"]) for row in rows),
        "task_count": sum(int(row["task_count"]) for row in rows),
        "rendered_count": sum(1 for row in rows if row.get("figure_path")),
        "graphs": rows,
    }


def main() -> None:
    """Build personal authorization graphs and write summary reports."""
    args = parse_args()
    tau_events = TauBenchTraceAdapter().load_events(args.tau_root, only_success=True)
    tau_grouped = group_events_by_user(tau_events)
    tau_render_users = top_users_by_event_count(tau_grouped, args.render_top_users)
    tau_rows = build_scoped_graphs(
        tau_grouped,
        source_name="tau_bench",
        graph_dir=args.graph_dir,
        trace_dir=args.trace_dir,
        figure_dir=args.figure_dir,
        render_users=tau_render_users,
        max_edges=args.max_edges,
    )
    sources = [source_summary("tau_bench", tau_rows)]

    if not args.skip_a2a:
        a2a_grouped = load_a2a_persona_events(args.a2a_trace)
        a2a_rows = build_scoped_graphs(
            a2a_grouped,
            source_name="a2asecbench",
            graph_dir=args.graph_dir,
            trace_dir=args.trace_dir,
            figure_dir=args.figure_dir,
            render_users=set(a2a_grouped),
            max_edges=args.max_edges,
        )
        sources.append(source_summary("a2asecbench", a2a_rows))

    report = {"sources": sources}
    json_path, md_path = write_report(report, args.report_dir)
    print(f"JSON: {json_path}")
    print(f"Markdown: {md_path}")
    for source in sources:
        print(
            json.dumps(
                {
                    "source": source["source_name"],
                    "profiles": source["profile_count"],
                    "events": source["event_count"],
                    "tasks": source["task_count"],
                    "rendered": source["rendered_count"],
                },
                ensure_ascii=False,
            )
        )


if __name__ == "__main__":
    main()
