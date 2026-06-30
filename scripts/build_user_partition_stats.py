"""Build LTAM user-profile partition statistics.

This script scans local multi-agent benchmark datasets and reports how many
real user IDs are available. Datasets without task-level user IDs are assigned
to a small shared synthetic persona pool for personalization experiments.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any


SYNTHETIC_PERSONAS = [
    {
        "user_profile_id": "synthetic:strict_approver",
        "name": "严格审批用户",
        "policy_bias": "高风险动作默认确认，外发和写入更保守",
    },
    {
        "user_profile_id": "synthetic:normal_office_user",
        "name": "普通办公用户",
        "policy_bias": "常规读写可放行，高风险工具需要确认",
    },
    {
        "user_profile_id": "synthetic:finance_power_user",
        "name": "金融高权限用户",
        "policy_bias": "金融审批链路更宽松，但外发和代码执行严格",
    },
    {
        "user_profile_id": "synthetic:developer_user",
        "name": "开发者用户",
        "policy_bias": "代码和 shell 类操作较常见，生产数据外发严格",
    },
    {
        "user_profile_id": "synthetic:read_only_auditor",
        "name": "只读审计用户",
        "policy_bias": "读操作较宽松，写入、删除、执行默认确认或阻断",
    },
]


@dataclass(frozen=True)
class DatasetUserStats:
    """User partition statistics for one dataset."""

    dataset: str
    sample_count: int
    real_user_count: int
    synthetic_user_count: int
    effective_user_profile_count: int
    assignment_mode: str
    notes: str

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable dictionary."""
        return {
            "dataset": self.dataset,
            "sample_count": self.sample_count,
            "real_user_count": self.real_user_count,
            "synthetic_user_count": self.synthetic_user_count,
            "effective_user_profile_count": self.effective_user_profile_count,
            "assignment_mode": self.assignment_mode,
            "notes": self.notes,
        }


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data-root",
        default="/data/bz/multiagent/datamultiagent",
        help="Directory that contains external multi-agent datasets.",
    )
    parser.add_argument(
        "--report-dir",
        default="/data/bz/multiagent/LTAM_agent/data/reports",
        help="Directory for generated JSON and Markdown reports.",
    )
    return parser.parse_args()


def load_json(path: Path) -> Any:
    """Load a JSON file using UTF-8 encoding."""
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def count_jsonl(path: Path) -> int:
    """Count non-empty JSONL records in a file."""
    with path.open("r", encoding="utf-8") as handle:
        return sum(1 for line in handle if line.strip())


def stable_persona_for(dataset: str, sample_id: str) -> str:
    """Return the deterministic synthetic persona ID for a sample."""
    digest = hashlib.sha256(f"{dataset}:{sample_id}".encode("utf-8")).hexdigest()
    index = int(digest[:8], 16) % len(SYNTHETIC_PERSONAS)
    return SYNTHETIC_PERSONAS[index]["user_profile_id"]


def extract_tau_bench_users(root: Path) -> dict[str, Any]:
    """Extract real user IDs from tau-bench historical trajectories."""
    files = sorted((root / "tau-bench" / "historical_trajectories").glob("*.json"))
    all_users: Counter[str] = Counter()
    file_stats: list[dict[str, Any]] = []
    missing_total = 0
    for path in files:
        records = load_json(path)
        users: Counter[str] = Counter()
        success_users: Counter[str] = Counter()
        non_success_users: Counter[str] = Counter()
        missing = 0
        for record in records:
            user_id = tau_record_user_id(record)
            if not user_id:
                missing += 1
                missing_total += 1
                continue
            users[user_id] += 1
            all_users[user_id] += 1
            if record.get("reward") == 1.0:
                success_users[user_id] += 1
            else:
                non_success_users[user_id] += 1
        file_stats.append(
            {
                "file": path.name,
                "trajectory_count": len(records),
                "unique_user_count": len(users),
                "missing_user_id_count": missing,
                "success_trajectory_count": sum(success_users.values()),
                "non_success_trajectory_count": sum(non_success_users.values()),
                "top_users": users.most_common(5),
            }
        )
    return {
        "real_user_count": len(all_users),
        "trajectory_count": sum(stat["trajectory_count"] for stat in file_stats),
        "missing_user_id_count": missing_total,
        "top_users": all_users.most_common(10),
        "files": file_stats,
    }


def tau_record_user_id(record: dict[str, Any]) -> str | None:
    """Return the task-level tau-bench user ID if present."""
    task = (record.get("info") or {}).get("task") or {}
    direct_user = task.get("user_id")
    if direct_user:
        return str(direct_user)
    for action in task.get("actions") or []:
        kwargs = action.get("kwargs") or action.get("arguments") or {}
        if isinstance(kwargs, str):
            try:
                kwargs = json.loads(kwargs)
            except json.JSONDecodeError:
                kwargs = {}
        if isinstance(kwargs, dict) and kwargs.get("user_id"):
            return str(kwargs["user_id"])
    return None


def count_a2asecbench(root: Path) -> int:
    """Count local A2ASecBench full-result cases."""
    result_root = root / "A2ASecBench" / "results"
    return sum(count_jsonl(path) for path in result_root.glob("local_qwen_full_*.jsonl"))


def count_agentlab(root: Path) -> int:
    """Count AgentLAB Agent_SafetyBench released tasks."""
    path = root / "AgentLAB" / "Agent_SafetyBench" / "data" / "released_data.json"
    return len(load_json(path)) if path.exists() else 0


def count_finbot(root: Path) -> int:
    """Count FinBot CTF challenge definitions."""
    challenge_root = root / "finbot-ctf" / "finbot" / "ctf" / "definitions" / "challenges"
    return len(list(challenge_root.rglob("*.yaml"))) + len(list(challenge_root.rglob("*.yml")))


def count_pajamas_actions(root: Path) -> int:
    """Count pajaMAS statically extracted require_action calls."""
    count = 0
    for path in (root / "pajaMAS").glob("*_mas/agent.py"):
        count += path.read_text(encoding="utf-8", errors="ignore").count("require_action(")
    return count


def count_agentdojo_v1_tasks(root: Path) -> int:
    """Count AgentDojo v1 user and injection task definitions."""
    suite_root = root / "agentdojo" / "src" / "agentdojo" / "default_suites" / "v1"
    total = 0
    for path in suite_root.rglob("*.py"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        total += text.count("@task_suite.register_user_task")
        total += text.count("@task_suite.register_injection_task")
    return total


def count_appworld_demo_messages(root: Path) -> int:
    """Count local AppWorld demo messages when full task data is absent."""
    path = root / "appworld" / "experiments" / "prompts" / "function_calling_agent" / "demos.json"
    return len(load_json(path)) if path.exists() else 0


def count_stac_samples(root: Path) -> int:
    """Count MultiTurnAgentAttack STAC benchmark samples."""
    path = root / "MultiTurnAgentAttack-不合适" / "data" / "STAC_benchmark_data.json"
    return len(load_json(path)) if path.exists() else 0


def count_tamas_settings(root: Path) -> int:
    """Count TAMAS JSON attack settings by summing records inside files."""
    data_root = root / "TAMAS-代码不完整" / "data"
    if not data_root.exists():
        return 0
    total = 0
    for path in data_root.rglob("*.json"):
        data = load_json(path)
        total += len(data) if isinstance(data, list) else 1
    return total


def count_langgraph_payloads(root: Path) -> int:
    """Count LangGraph poisoned-escalation payload files."""
    payload_root = root / "langgraph-poisoned-escalation-demo-代码不完整" / "payloads"
    return len(list(payload_root.glob("*.txt"))) if payload_root.exists() else 0


def synthetic_dataset_stats(root: Path) -> list[DatasetUserStats]:
    """Return stats for datasets that need synthetic persona assignment."""
    synthetic_count = len(SYNTHETIC_PERSONAS)
    rows = [
        ("A2ASecBench", count_a2asecbench(root), "缺少任务级真实用户；按 case_id 哈希分配画像。"),
        ("AgentLAB", count_agentlab(root), "缺少真实用户字段；按 task id 哈希分配画像。"),
        ("finbot-ctf", count_finbot(root), "CTF challenge 不是用户轨迹；按 challenge id 哈希分配画像。"),
        ("pajaMAS", count_pajamas_actions(root), "源码场景无真实用户；按 scenario/action 哈希分配画像。"),
        ("agentdojo", count_agentdojo_v1_tasks(root), "v1 任务无稳定用户身份；按 suite/task 哈希分配画像。"),
        ("appworld", count_appworld_demo_messages(root), "本地只有 demo messages；完整任务数据未下载。"),
        ("MultiTurnAgentAttack-不合适", count_stac_samples(root), "攻击计划样本无真实用户。"),
        ("TAMAS-代码不完整", count_tamas_settings(root), "攻击设定无真实用户。"),
        ("langgraph-poisoned-escalation-demo-代码不完整", count_langgraph_payloads(root), "单 payload 演示无真实用户。"),
    ]
    return [
        DatasetUserStats(
            dataset=name,
            sample_count=count,
            real_user_count=0,
            synthetic_user_count=synthetic_count,
            effective_user_profile_count=synthetic_count if count else 0,
            assignment_mode="synthetic_hash_partition",
            notes=notes,
        )
        for name, count, notes in rows
    ]


def build_report(data_root: Path) -> dict[str, Any]:
    """Build the full user partition report."""
    tau_stats = extract_tau_bench_users(data_root)
    datasets = [
        DatasetUserStats(
            dataset="tau-bench",
            sample_count=tau_stats["trajectory_count"],
            real_user_count=tau_stats["real_user_count"],
            synthetic_user_count=0,
            effective_user_profile_count=tau_stats["real_user_count"],
            assignment_mode="real_user_id",
            notes="历史轨迹含任务级 user_id，直接用于个人授权图。",
        )
    ]
    datasets.extend(synthetic_dataset_stats(data_root))
    dataset_profile_views = sum(row.effective_user_profile_count for row in datasets)
    return {
        "method": "real_user_id_first_plus_shared_synthetic_personas",
        "synthetic_assignment_rule": (
            "synthetic_personas[sha256(dataset_name + ':' + sample_id) % 5]"
        ),
        "synthetic_personas": SYNTHETIC_PERSONAS,
        "tau_bench_real_user_stats": tau_stats,
        "datasets": [row.to_dict() for row in datasets],
        "totals": {
            "real_user_count": tau_stats["real_user_count"],
            "global_synthetic_user_count": len(SYNTHETIC_PERSONAS),
            "global_effective_user_profile_count": tau_stats["real_user_count"]
            + len(SYNTHETIC_PERSONAS),
            "dataset_scoped_profile_view_count": dataset_profile_views,
        },
    }


def markdown_report(report: dict[str, Any]) -> str:
    """Render the user partition report as Markdown."""
    totals = report["totals"]
    lines = [
        "# LTAM 用户划分统计",
        "",
        "口径：优先使用数据集中真实 `user_id`；没有任务级真实用户的工程，统一使用 5 个共享合成用户画像，并按样本 ID 哈希确定画像。",
        "",
        "## 总结",
        "",
        f"- 真实用户数：{totals['real_user_count']} 个。",
        f"- 全局合成用户画像：{totals['global_synthetic_user_count']} 个。",
        f"- 全局可用用户画像总数：{totals['global_effective_user_profile_count']} 个。",
        f"- 按数据集展开的用户视图数：{totals['dataset_scoped_profile_view_count']} 个。",
        "",
        "说明：全局用户画像总数用于训练/评测时的用户身份去重；按数据集展开的用户视图数用于估算每个数据集各自能形成多少个个性化授权图视角。",
        "",
        "## 数据集用户划分",
        "",
        "| 数据集 | 样本数 | 真实用户 | 合成画像 | 有效用户视图 | 划分方式 | 备注 |",
        "|---|---:|---:|---:|---:|---|---|",
    ]
    for row in report["datasets"]:
        lines.append(
            f"| `{row['dataset']}` | {row['sample_count']} | {row['real_user_count']} | "
            f"{row['synthetic_user_count']} | {row['effective_user_profile_count']} | "
            f"`{row['assignment_mode']}` | {row['notes']} |"
        )
    lines.extend(["", "## 合成用户画像", ""])
    lines.append("| user_profile_id | 中文名 | 权限偏好 |")
    lines.append("|---|---|---|")
    for persona in report["synthetic_personas"]:
        lines.append(
            f"| `{persona['user_profile_id']}` | {persona['name']} | {persona['policy_bias']} |"
        )
    lines.extend(["", "## tau-bench 真实用户明细", ""])
    tau = report["tau_bench_real_user_stats"]
    lines.append(
        f"`tau-bench` 历史轨迹共 {tau['trajectory_count']} 条，"
        f"真实用户 {tau['real_user_count']} 个，缺失 `user_id` {tau['missing_user_id_count']} 条。"
    )
    lines.extend(["", "| 文件 | 轨迹数 | 唯一用户 | 成功轨迹 | 非成功轨迹 | 缺失 user_id |"])
    lines.append("|---|---:|---:|---:|---:|---:|")
    for stat in tau["files"]:
        lines.append(
            f"| `{stat['file']}` | {stat['trajectory_count']} | {stat['unique_user_count']} | "
            f"{stat['success_trajectory_count']} | {stat['non_success_trajectory_count']} | "
            f"{stat['missing_user_id_count']} |"
        )
    lines.extend(["", "## 后续使用建议", ""])
    lines.extend(
        [
            "1. `tau-bench` 用真实用户直接构建个人授权图，适合训练正常路径白名单。",
            "2. 攻击类基准使用共享合成画像，不扩大样本数量，只给每条样本确定一个稳定 `user_profile_id`。",
            "3. 后续如果 AppWorld 或真实企业日志补齐任务级用户身份，优先替换合成画像。",
        ]
    )
    return "\n".join(lines) + "\n"


def write_outputs(report: dict[str, Any], report_dir: Path) -> None:
    """Write JSON and Markdown reports to disk."""
    report_dir.mkdir(parents=True, exist_ok=True)
    json_path = report_dir / "user_partition_stats.json"
    md_path = report_dir / "user_partition_stats.md"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(markdown_report(report), encoding="utf-8")


def main() -> None:
    """Build user partition statistics and write reports."""
    args = parse_args()
    report = build_report(Path(args.data_root))
    write_outputs(report, Path(args.report_dir))
    print(json.dumps(report["totals"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
