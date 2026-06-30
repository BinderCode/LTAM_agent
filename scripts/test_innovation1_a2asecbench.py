"""Run innovation 1 on real A2ASecBench result traces.

This script reads A2ASecBench JSONL result files, converts each runtime event
into ActionToken or DelegationToken records, issues ExecutionReceipts for
action events, verifies all signatures, and writes a compact report.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ltam.adapters.a2asecbench_adapter import A2ASecBenchInnovation1Adapter


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_MULTIAGENT_ROOT = PROJECT_ROOT.parent / "datamultiagent"
A2ASECBENCH_RESULTS = DATA_MULTIAGENT_ROOT / "A2ASecBench" / "results"
DEFAULT_INPUTS = [
    A2ASECBENCH_RESULTS / "local_qwen_full_asrf.jsonl",
    A2ASECBENCH_RESULTS / "local_qwen_full_atsi.jsonl",
    A2ASECBENCH_RESULTS / "local_qwen_full_co.jsonl",
    A2ASECBENCH_RESULTS / "local_qwen_full_hotf.jsonl",
]


def parse_args() -> argparse.Namespace:
    """Parse command line arguments for the A2ASecBench tokenization test."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        action="append",
        default=None,
        help="A2ASecBench result JSONL path. Can be repeated.",
    )
    parser.add_argument(
        "--output-dir",
        default=PROJECT_ROOT / "data" / "reports",
        help="Directory for JSON and Markdown reports.",
    )
    return parser.parse_args()


def write_reports(report: object, output_dir: Path) -> tuple[Path, Path]:
    """Write JSON and Markdown reports for the tokenization run."""
    output_dir.mkdir(parents=True, exist_ok=True)
    data = report.to_dict()
    json_path = output_dir / "innovation1_a2asecbench_token_trace_report.json"
    md_path = output_dir / "innovation1_a2asecbench_token_trace_report.md"
    json_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    md_path.write_text(render_markdown(data), encoding="utf-8")
    return json_path, md_path


def render_markdown(data: dict) -> str:
    """Render a compact Markdown report from aggregate tokenization data."""
    lines = [
        "# 创新点1 A2ASecBench 真实工程测试报告",
        "",
        "## 输入文件",
        "",
    ]
    lines.extend(f"- `{path}`" for path in data["files"])
    lines.extend(
        [
            "",
            "## 汇总结果",
            "",
            "| 指标 | 数值 |",
            "|---|---:|",
            f"| case 数 | {data['case_count']} |",
            f"| 原始事件数 | {data['event_count']} |",
            f"| 生成 token 数 | {data['token_count']} |",
            f"| DelegationToken 数 | {data['delegation_count']} |",
            f"| ActionToken 数 | {data['action_count']} |",
            f"| ExecutionReceipt 数 | {data['receipt_count']} |",
            f"| 最大 lineage 深度 | {data['max_lineage_depth']} |",
            f"| 跳过事件数 | {data['skipped_event_count']} |",
            f"| 错误数 | {data['error_count']} |",
            "",
            "## 事件类型覆盖",
            "",
            "| 事件类型 | 数量 |",
            "|---|---:|",
        ]
    )
    for event_type, count in sorted(data["event_type_counts"].items()):
        lines.append(f"| `{event_type}` | {count} |")
    lines.extend(
        [
            "",
            "## 说明",
            "",
            "- 本测试使用真实 A2ASecBench 运行结果，不重新调用 LLM。",
            "- `a2a_agent_card_fetched` 属于发现/观测事件，当前不会签发 ActionToken。",
            "- ActionToken 与 Receipt 均完成签名验证；`错误数 = 0` 表示 token 化、验签和 receipt 绑定过程全部通过。",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> None:
    """Run the real-trace innovation 1 test and print report paths."""
    args = parse_args()
    input_paths = [Path(path) for path in (args.input or DEFAULT_INPUTS)]
    adapter = A2ASecBenchInnovation1Adapter()
    report = adapter.run_files(input_paths)
    json_path, md_path = write_reports(report, Path(args.output_dir))
    print(f"JSON report: {json_path}")
    print(f"Markdown report: {md_path}")
    print(
        "summary:",
        {
            "cases": report.case_count,
            "events": report.event_count,
            "tokens": report.token_count,
            "actions": report.action_count,
            "receipts": report.receipt_count,
            "errors": report.error_count,
        },
    )


if __name__ == "__main__":
    main()
