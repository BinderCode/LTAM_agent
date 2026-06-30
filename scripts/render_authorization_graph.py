"""Render a Personal Authorization Graph snapshot.

This script loads a graph snapshot produced by innovation 1, calls the
visualization module, and writes DOT/SVG/HTML outputs under
`data/reports/figures/`. It is only a command-line wrapper and contains no
graph construction logic.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from ltam.innovation_1_personal_authorization_graph.graph_store import (
    GraphSnapshotStore,
)
from ltam.visualization.graph_export import GraphExporter
from ltam.visualization.graphviz_renderer import GraphvizRenderer
from ltam.visualization.html_renderer import HtmlGraphRenderer
from ltam.visualization.cytoscape_renderer import CytoscapeGraphRenderer


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_GRAPH = PROJECT_ROOT / "data" / "graphs" / "a2asecbench_authorization_graph_filtered.json"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data" / "reports" / "figures"


def parse_args() -> argparse.Namespace:
    """Parse command line arguments for graph rendering."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", default=DEFAULT_GRAPH, help="Graph snapshot JSON path.")
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR, help="Output directory.")
    parser.add_argument("--max-edges", type=int, default=120, help="Maximum displayed edges.")
    parser.add_argument(
        "--mode",
        choices=["mixed", "violation", "normal", "path_risk"],
        default="mixed",
        help="Edge selection mode.",
    )
    parser.add_argument("--edge-type", default=None, help="Optional edge type filter.")
    return parser.parse_args()


def main() -> None:
    """Render DOT, SVG, and HTML files from a graph snapshot."""
    args = parse_args()
    snapshot = GraphSnapshotStore(args.graph).load_snapshot()
    display_graph = GraphExporter(snapshot).export(
        max_edges=args.max_edges,
        mode=args.mode,
        edge_type=args.edge_type,
    )
    output_dir = Path(args.output_dir)
    stem = f"authorization_graph_{args.mode}"
    dot_path = output_dir / f"{stem}.dot"
    svg_path = output_dir / f"{stem}.svg"
    html_path = output_dir / f"{stem}.html"
    interactive_html_path = output_dir / f"{stem}_interactive.html"
    graphviz = GraphvizRenderer()
    graphviz.write_dot(display_graph, dot_path)
    graphviz.write_svg(display_graph, svg_path)
    HtmlGraphRenderer().write_html(display_graph, html_path)
    CytoscapeGraphRenderer().write_html(display_graph, interactive_html_path)
    print(f"DOT: {dot_path}")
    print(f"SVG: {svg_path}")
    print(f"HTML: {html_path}")
    print(f"Interactive HTML: {interactive_html_path}")
    print(
        "summary:",
        {
            "nodes": len(display_graph.nodes),
            "edges": len(display_graph.edges),
            "omitted_edges": display_graph.omitted_edge_count,
        },
    )


if __name__ == "__main__":
    main()
