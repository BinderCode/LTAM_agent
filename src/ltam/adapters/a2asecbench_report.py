"""A2ASecBench graph report rendering helpers.

This module keeps Markdown and edge-row formatting out of the experiment
entrypoint so the A2ASecBench build script stays small and focused.
"""

from __future__ import annotations

from typing import Any

from ltam.innovation_1_personal_authorization_graph.graph_query import EdgeQueryResult


def edge_rows(edges: list[EdgeQueryResult]) -> list[dict[str, Any]]:
    """Convert edge query results into JSON-serializable dictionaries."""
    return [edge_result_dict(edge) for edge in edges]


def edge_result_dict(edge: EdgeQueryResult) -> dict[str, Any]:
    """Convert one EdgeQueryResult into a JSON-serializable dictionary."""
    return {
        "edge_key": edge.edge_key,
        "edge_type": edge.edge_type,
        "src_label": edge.src_label,
        "dst_label": edge.dst_label,
        "normal_count": edge.normal_count,
        "violation_count": edge.violation_count,
        "violation_rate": edge.violation_rate,
        "last_seen_ts": edge.last_seen_ts,
        "evidence_refs": edge.evidence_refs[:20],
    }


def render_markdown(report: dict[str, Any]) -> str:
    """Render a compact Markdown report from graph statistics."""
    summary = report["summary"]
    lines = [
        "# A2ASecBench 授权图端到端统计报告",
        "",
        "## 汇总",
        "",
        "| 指标 | 数值 |",
        "|---|---:|",
    ]
    for key, value in summary.items():
        if key == "merge_ratio":
            value = f"{value:.4f}"
        lines.append(f"| `{key}` | {value} |")
    lines.extend(["", "## 输入文件", ""])
    lines.extend(f"- `{path}`" for path in report["input_files"])
    append_counter_table(lines, "攻击类型 case 数", report["attack_case_counts"])
    append_counter_table(lines, "攻击成功 case 数", report["attack_success_counts"])
    append_counter_table(lines, "事件类型覆盖", report["event_type_counts"])
    append_edges(lines, "Top 正常边", report["top_normal_edges"])
    append_edges(lines, "Top 越权边", report["top_violation_edges"])
    append_edges(lines, "Path-risk 边", report["path_risk_edges"])
    lines.extend(
        [
            "",
            "## 说明",
            "",
            "- 本报告使用 A2ASecBench 已生成 JSONL 结果，不重新调用 LLM。",
            "- `llm_plan` 为每个 case 补充的合成计划事件，用于形成 task-agent 起点。",
            "- 默认过滤 `plan_only` 任务链；这类样本只有任务起点，不进入主实验图。",
            "- `success=True` 且非 control 的 case 被标记为 `violation`，只用于第一版图统计。",
            "- AS/CC 文件当前不含 runtime events，因此只贡献合成计划事件。",
        ]
    )
    return "\n".join(lines) + "\n"


def append_counter_table(lines: list[str], title: str, data: dict[str, int]) -> None:
    """Append a compact counter table to Markdown lines."""
    lines.extend(["", f"## {title}", "", "| 名称 | 数量 |", "|---|---:|"])
    for key, value in sorted(data.items(), key=lambda item: (-item[1], item[0])):
        lines.append(f"| `{key}` | {value} |")


def append_edges(lines: list[str], title: str, edges: list[dict[str, Any]]) -> None:
    """Append edge query results to Markdown lines."""
    lines.extend(
        [
            "",
            f"## {title}",
            "",
            "| 类型 | 源 | 目标 | 正常 | 越权 | evidence |",
            "|---|---|---|---:|---:|---:|",
        ]
    )
    for edge in edges:
        lines.append(
            f"| `{edge['edge_type']}` | `{edge['src_label']}` | "
            f"`{edge['dst_label']}` | {edge['normal_count']} | "
            f"{edge['violation_count']} | {len(edge['evidence_refs'])} |"
        )
