"""Build user preference snapshots from trusted LTAM traces.

This script converts action and violation trace labels into abstract user
feedback signals, then writes per-user preference overlays. It is an offline
data-preparation script and does not mutate the global authorization graph.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ltam.innovation_1_personal_authorization_graph.preference_update import (
    PreferenceUpdater,
)
from ltam.innovation_1_personal_authorization_graph.trusted_trace_schema import (
    TrustedTraceEvent,
)
from ltam.innovation_1_personal_authorization_graph.trusted_trace_store import (
    TrustedTraceStore,
)
from ltam.innovation_1_personal_authorization_graph.user_preference_schema import (
    UserPreferenceSnapshot,
)
from ltam.innovation_1_personal_authorization_graph.user_preference_store import (
    UserPreferenceStore,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    """Build and save user preference snapshots from a trusted trace file."""
    args = parse_args()
    events = TrustedTraceStore(args.trace).read_all()
    feedback_events = [
        event
        for event in (to_feedback_event(item) for item in events)
        if event is not None
    ]
    snapshots: dict[str, UserPreferenceSnapshot] = {}
    PreferenceUpdater().update_many(snapshots, feedback_events)
    output_path = UserPreferenceStore(args.output).save_snapshots(snapshots)
    report = build_report(output_path, events, feedback_events, snapshots)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--trace",
        type=Path,
        default=PROJECT_ROOT / "data/traces/a2asecbench_trusted_trace_filtered.jsonl",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "data/preferences/a2asecbench_user_preferences.json",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=PROJECT_ROOT / "data/reports/a2asecbench_user_preference_report.json",
    )
    return parser.parse_args()


def to_feedback_event(event: TrustedTraceEvent) -> TrustedTraceEvent | None:
    """Convert action-like trusted events into feedback events when possible."""
    if event.event_type == "feedback":
        return event
    if event.event_type not in {"action", "violation"}:
        return None
    if not event.action_type or not event.resource_label or not event.destination_class:
        return None
    feedback = "deny" if event.label == "violation" else "confirm"
    return TrustedTraceEvent(
        event_id=f"pref:{event.event_id}",
        user_id=event.user_id,
        task_id=event.task_id,
        task_type=event.task_type,
        agent_id=event.agent_id,
        agent_role=event.agent_role,
        event_type="feedback",
        timestamp=event.timestamp,
        label="violation" if feedback == "deny" else "benign",
        parent_event_id=event.event_id,
        parent_token_id=event.parent_token_id,
        token_id=event.token_id,
        branch_id=event.branch_id,
        action_type=event.action_type,
        resource_label=event.resource_label,
        destination_class=event.destination_class,
        params_hash=event.params_hash,
        lineage_hash=event.lineage_hash,
        metadata={"feedback": feedback, "source_event_type": event.event_type},
    )


def build_report(
    output_path: Path,
    raw_events: list[TrustedTraceEvent],
    feedback_events: list[TrustedTraceEvent],
    snapshots: dict[str, UserPreferenceSnapshot],
) -> dict[str, object]:
    """Build a compact data-preparation report."""
    return {
        "output": str(output_path),
        "raw_event_count": len(raw_events),
        "feedback_event_count": len(feedback_events),
        "user_count": len(snapshots),
        "total_preference_edges": sum(item.edge_count for item in snapshots.values()),
        "total_feedback_count": sum(
            item.total_feedback_count for item in snapshots.values()
        ),
        "users": {
            user_id: {
                "edge_count": snapshot.edge_count,
                "total_feedback_count": snapshot.total_feedback_count,
            }
            for user_id, snapshot in sorted(snapshots.items())
        },
    }


if __name__ == "__main__":
    main()
