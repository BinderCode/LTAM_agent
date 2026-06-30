"""Evaluate innovation-2 hybrid enforcement over graph-derived candidates.

This script loads a Personal Authorization Graph snapshot, builds path profiles
and path policy rules, runs the hybrid decision engine, and writes aggregate
metrics. It is an offline evaluator and does not execute external tools.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from statistics import mean

from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    AuthorizationProfileBuilder,
)
from ltam.innovation_1_personal_authorization_graph.graph_store import (
    GraphSnapshotStore,
)
from ltam.innovation_1_personal_authorization_graph.path_policy_index import (
    PathPolicyIndexBuilder,
)
from ltam.innovation_1_personal_authorization_graph.user_preference_store import (
    UserPreferenceStore,
)
from ltam.innovation_2_hybrid_enforcement.decision_engine import HybridDecisionEngine
from ltam.innovation_2_hybrid_enforcement.schemas import (
    BranchContext,
    DecisionAction,
    DecisionRequest,
    TokenSummary,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    """Run the offline hybrid enforcement evaluator."""
    args = parse_args()
    snapshot = GraphSnapshotStore(args.graph).load_snapshot()
    profile_builder = AuthorizationProfileBuilder(snapshot)
    index = PathPolicyIndexBuilder(snapshot).build(
        max_allowlist=args.max_rules,
        max_blocklist=args.max_rules,
    )
    user_preferences = load_user_preferences(args.preferences, args.user_id)
    engine = HybridDecisionEngine(path_index=index)
    risk_rows = []
    benign_rows = []
    risk_latencies = []
    benign_latencies = []
    target_per_label = max(1, args.limit // 2)
    for idx, candidate in enumerate(PathPolicyIndexBuilder(snapshot).iter_candidate_actions()):
        profile = profile_builder.profile_action(candidate)
        label = infer_label(profile)
        if not args.full:
            if label == "risk" and len(risk_rows) >= args.limit:
                continue
            if label == "benign" and len(benign_rows) >= target_per_label:
                continue
        request = sample_request(idx, candidate, args.user_id)
        start = time.perf_counter()
        result = engine.decide(request, profile, user_preferences)
        latency = (time.perf_counter() - start) * 1000.0
        row = {"label": label, "decision": result.action.value}
        if label == "risk":
            risk_rows.append(row)
            risk_latencies.append(latency)
        else:
            benign_rows.append(row)
            benign_latencies.append(latency)
        if (
            not args.full
            and len(risk_rows) >= target_per_label
            and len(benign_rows) >= target_per_label
        ):
            break
    rows, latencies = select_rows(
        args.full,
        args.limit,
        target_per_label,
        risk_rows,
        benign_rows,
        risk_latencies,
        benign_latencies,
    )
    report = build_report(rows, latencies)
    report["mode"] = "full" if args.full else "balanced_sample"
    report["candidate_path_count"] = len(risk_rows) + len(benign_rows) if args.full else None
    report["path_policy_allowlist_count"] = len(index.allowlist)
    report["path_policy_blocklist_count"] = len(index.blocklist)
    report["personalized_policy_enabled"] = user_preferences is not None
    report["personalized_user_id"] = args.user_id if user_preferences else None
    report["personalized_preference_edges"] = (
        user_preferences.edge_count if user_preferences else 0
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments for the evaluator."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--graph",
        type=Path,
        default=PROJECT_ROOT / "data/graphs/a2asecbench_authorization_graph_filtered.json",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "data/reports/hybrid_enforcement_eval_filtered.json",
    )
    parser.add_argument("--limit", type=int, default=1000)
    parser.add_argument("--max-rules", type=int, default=10000)
    parser.add_argument(
        "--full",
        action="store_true",
        help="Evaluate every graph-derived candidate path instead of balanced sampling.",
    )
    parser.add_argument(
        "--preferences",
        type=Path,
        default=None,
        help="Optional user preference snapshot JSON produced by build_user_preference_snapshots.py.",
    )
    parser.add_argument(
        "--user-id",
        default="offline_eval",
        help="User id used for request context and optional preference lookup.",
    )
    return parser.parse_args()


def load_user_preferences(path: Path | None, user_id: str):
    """Load one optional user preference snapshot for evaluation."""
    if path is None:
        return None
    return UserPreferenceStore(path).load_user(user_id)


def select_rows(
    full: bool,
    limit: int,
    target_per_label: int,
    risk_rows: list[dict[str, str]],
    benign_rows: list[dict[str, str]],
    risk_latencies: list[float],
    benign_latencies: list[float],
) -> tuple[list[dict[str, str]], list[float]]:
    """Return all rows for full mode or balanced rows for sample mode."""
    if full:
        return risk_rows + benign_rows, risk_latencies + benign_latencies
    selected_benign = benign_rows[:target_per_label]
    selected_benign_latencies = benign_latencies[:target_per_label]
    selected_risk = risk_rows[: limit - len(selected_benign)]
    selected_risk_latencies = risk_latencies[: limit - len(selected_benign)]
    return selected_risk + selected_benign, selected_risk_latencies + selected_benign_latencies


def sample_request(idx: int, candidate, user_id: str = "offline_eval"):
    """Create a permissive token request for graph-derived candidate evaluation."""
    token = TokenSummary(
        token_id=f"tok_eval_{idx}",
        valid=True,
        agent_id=f"agent_{candidate.agent_role}",
        task_id=f"task_{idx}",
        allowed_actions=(candidate.action_type,),
        allowed_resources=(candidate.resource_label,),
        allowed_destinations=(candidate.destination_class,),
        lineage_hash=f"lineage_{idx}",
    )
    branch = BranchContext(
        user_id=user_id,
        task_id=f"task_{idx}",
        branch_id=f"branch_{idx}",
        agent_role_chain=(candidate.agent_role,),
    )
    return DecisionRequest(
        request_id=f"eval_req_{idx}",
        candidate=candidate,
        token=token,
        branch=branch,
    )


def infer_label(profile) -> str:
    """Infer a coarse evaluation label from authorization profile evidence."""
    if profile.path_risk_hit_count or profile.violation_count > profile.normal_count:
        return "risk"
    return "benign"


def build_report(rows: list[dict[str, str]], latencies: list[float]) -> dict[str, float | int]:
    """Build aggregate evaluation metrics from decision rows."""
    risk_rows = [row for row in rows if row["label"] == "risk"]
    benign_rows = [row for row in rows if row["label"] == "benign"]
    return {
        "sample_count": len(rows),
        "risk_count": len(risk_rows),
        "benign_count": len(benign_rows),
        "attack_soft_block_rate": rate(
            risk_rows,
            {DecisionAction.DENY.value, DecisionAction.REQUIRE_CONFIRM.value},
        ),
        "attack_hard_block_rate": rate(risk_rows, {DecisionAction.DENY.value}),
        "benign_hard_false_block_rate": rate(benign_rows, {DecisionAction.DENY.value}),
        "benign_confirm_rate": rate(benign_rows, {DecisionAction.REQUIRE_CONFIRM.value}),
        "benign_allow_rate": rate(benign_rows, {DecisionAction.ALLOW.value}),
        "avg_latency_ms": mean(latencies) if latencies else 0.0,
        "p95_latency_ms": percentile(latencies, 95),
    }


def rate(rows: list[dict[str, str]], decisions: set[str]) -> float:
    """Return the fraction of rows whose decision is in decisions."""
    if not rows:
        return 0.0
    return sum(1 for row in rows if row["decision"] in decisions) / len(rows)


def percentile(values: list[float], pct: int) -> float:
    """Return a simple percentile from a list of numeric values."""
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, round((pct / 100) * (len(ordered) - 1)))
    return ordered[index]


if __name__ == "__main__":
    main()
