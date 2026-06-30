"""Query an LTAM authorization path profile.

This script loads a Personal Authorization Graph snapshot and profiles one
candidate side-effect action. It is a CLI wrapper only; the reusable logic lives
in `authorization_profile.py`.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ltam.innovation_1_personal_authorization_graph.authorization_profile import (
    AuthorizationProfileBuilder,
    CandidateAction,
)
from ltam.innovation_1_personal_authorization_graph.graph_store import (
    GraphSnapshotStore,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_GRAPH = PROJECT_ROOT / "data" / "graphs" / "a2asecbench_authorization_graph_filtered.json"


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", default=DEFAULT_GRAPH, help="Graph snapshot JSON path.")
    parser.add_argument("--task-type", required=True, help="Candidate task type.")
    parser.add_argument("--agent-role", required=True, help="Candidate agent role.")
    parser.add_argument("--action-type", required=True, help="Candidate action type.")
    parser.add_argument("--resource-label", required=True, help="Candidate resource label.")
    parser.add_argument("--destination-class", required=True, help="Candidate destination class.")
    parser.add_argument("--trust-domain", default="local", help="Candidate trust domain.")
    parser.add_argument(
        "--evidence-limit",
        type=int,
        default=5,
        help="Maximum evidence refs printed per edge.",
    )
    parser.add_argument(
        "--path-risk-limit",
        type=int,
        default=10,
        help="Maximum related path-risk edges printed.",
    )
    return parser.parse_args()


def main() -> None:
    """Load graph, build candidate profile, and print JSON."""
    args = parse_args()
    snapshot = GraphSnapshotStore(args.graph).load_snapshot()
    candidate = CandidateAction(
        task_type=args.task_type,
        agent_role=args.agent_role,
        action_type=args.action_type,
        resource_label=args.resource_label,
        destination_class=args.destination_class,
        trust_domain=args.trust_domain,
    )
    profile = AuthorizationProfileBuilder(snapshot).profile_action(candidate)
    print(
        json.dumps(
            profile.to_dict(
                evidence_limit=args.evidence_limit,
                path_risk_limit=args.path_risk_limit,
            ),
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
