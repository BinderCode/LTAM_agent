"""Build LTAM path-level allowlist and blocklist reports.

This script loads a Personal Authorization Graph snapshot, extracts stable
normal paths and risky paths, and writes JSON/Markdown reports. It is an
offline report builder; online enforcement belongs to innovation 2.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ltam.innovation_1_personal_authorization_graph.graph_store import (
    GraphSnapshotStore,
)
from ltam.innovation_1_personal_authorization_graph.path_policy_index import (
    PathPolicyIndex,
    PathPolicyIndexBuilder,
    PathPolicyRule,
    PathPolicyThresholds,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_GRAPH = PROJECT_ROOT / "data" / "graphs" / "a2asecbench_authorization_graph_filtered.json"
DEFAULT_JSON = PROJECT_ROOT / "data" / "policies" / "a2asecbench_path_policy_index_filtered.json"
DEFAULT_MD = PROJECT_ROOT / "data" / "reports" / "a2asecbench_path_policy_index_filtered.md"


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", default=DEFAULT_GRAPH, help="Graph snapshot JSON path.")
    parser.add_argument("--json-output", default=DEFAULT_JSON, help="Output JSON path.")
    parser.add_argument("--md-output", default=DEFAULT_MD, help="Output Markdown report path.")
    parser.add_argument("--max-allowlist", type=int, default=200, help="Maximum allowlist rows.")
    parser.add_argument("--max-blocklist", type=int, default=200, help="Maximum blocklist rows.")
    parser.add_argument("--allow-min-normal", type=int, default=5, help="Allowlist support threshold.")
    parser.add_argument(
        "--allow-max-rate",
        type=float,
        default=0.25,
        help="Allowlist maximum aggregate violation-rate threshold.",
    )
    parser.add_argument(
        "--block-min-violation",
        type=int,
        default=5,
        help="Blocklist conservative violation support threshold.",
    )
    parser.add_argument(
        "--block-min-rate",
        type=float,
        default=0.5,
        help="Blocklist aggregate violation-rate threshold.",
    )
    parser.add_argument(
        "--block-min-path-risk",
        type=int,
        default=1,
        help="Blocklist related path-risk hit threshold.",
    )
    return parser.parse_args()


def main() -> None:
    """Build the path policy index and write reports."""
    args = parse_args()
    thresholds = PathPolicyThresholds(
        allowlist_min_normal_support=args.allow_min_normal,
        allowlist_max_violation_rate=args.allow_max_rate,
        blocklist_min_violation_support=args.block_min_violation,
        blocklist_min_violation_rate=args.block_min_rate,
        blocklist_min_path_risk_hits=args.block_min_path_risk,
    )
    snapshot = GraphSnapshotStore(args.graph).load_snapshot()
    index = PathPolicyIndexBuilder(snapshot).build(
        thresholds=thresholds,
        max_allowlist=args.max_allowlist,
        max_blocklist=args.max_blocklist,
    )
    write_json(index, args.json_output)
    write_markdown(index, args.md_output)
    print(f"JSON: {args.json_output}")
    print(f"Markdown: {args.md_output}")
    print(
        "summary:",
        {
            "candidate_paths": index.candidate_path_count,
            "allowlist": len(index.allowlist),
            "blocklist": len(index.blocklist),
        },
    )


def write_json(index: PathPolicyIndex, path: str | Path) -> Path:
    """Write the policy index as JSON."""
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(index.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return output


def write_markdown(index: PathPolicyIndex, path: str | Path) -> Path:
    """Write a compact Markdown report for manual inspection."""
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    sections = [
        "# A2ASecBench 路径级白名单与黑名单",
        "",
        "## 汇总",
        "",
        "| 指标 | 数值 |",
        "|---|---:|",
        f"| 候选完整路径数 | {index.candidate_path_count} |",
        f"| 正常路径白名单 | {len(index.allowlist)} |",
        f"| 风险路径黑名单 | {len(index.blocklist)} |",
        "",
        "## 正常路径白名单 Top 30",
        "",
        _rules_table(index.allowlist[:30]),
        "",
        "## 风险路径黑名单 Top 30",
        "",
        _rules_table(index.blocklist[:30]),
        "",
        "## 说明",
        "",
        "- 白名单表示高频、低风险、无 path-risk 命中的稳定正常路径。",
        "- 黑名单表示高频 violation 或与 path-risk 共享证据的风险路径。",
        "- 本报告只生成候选规则，不直接执行在线拦截。",
    ]
    output.write_text("\n".join(sections) + "\n", encoding="utf-8")
    return output


def _rules_table(rules: list[PathPolicyRule]) -> str:
    """Return a Markdown table for path policy rules."""
    if not rules:
        return "_无_"
    lines = [
        "| 类型 | path_id | task | agent | action | resource | destination | normal_support | violation_support | violation_rate | path_risk | reason |",
        "|---|---|---|---|---|---|---|---:|---:|---:|---:|---|",
    ]
    for rule in rules:
        candidate = rule.candidate
        lines.append(
            "| "
            f"`{rule.list_type}` | `{rule.path_id}` | `{candidate.task_type}` | "
            f"`{candidate.agent_role}` | `{candidate.action_type}` | "
            f"`{candidate.resource_label}` | `{candidate.destination_class}` | "
            f"{rule.normal_support} | {rule.violation_support} | "
            f"{rule.violation_rate:.4f} | {rule.path_risk_hit_count} | "
            f"`{rule.reason}` |"
        )
    return "\n".join(lines)


if __name__ == "__main__":
    main()
