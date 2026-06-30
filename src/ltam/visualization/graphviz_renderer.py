"""Graphviz renderer for LTAM graphs.

This module renders exported graph structures into DOT and SVG files. It
belongs to the visualization layer and must not implement graph update, trace
projection, or enforcement logic.
"""

from __future__ import annotations

import html
import shutil
import subprocess
from pathlib import Path

from ltam.visualization.graph_export import DisplayEdge, DisplayGraph


class GraphvizRenderer:
    """Render DisplayGraph objects as DOT and SVG."""

    def to_dot(self, graph: DisplayGraph) -> str:
        """Return a Graphviz DOT representation."""
        lines = [
            "digraph LTAMAuthorizationGraph {",
            "  graph [rankdir=LR, bgcolor=\"white\"];",
            "  node [shape=box, style=\"rounded,filled\", fontname=\"Arial\"];",
            "  edge [fontname=\"Arial\", arrowsize=0.7];",
        ]
        for node in graph.nodes.values():
            lines.append(
                f"  {self._quote(node.node_key)} "
                f"[label={self._quote(node.label)}, fillcolor={self._quote(node.color)}];"
            )
        for edge in graph.edges:
            lines.append(
                f"  {self._quote(edge.src_node_key)} -> {self._quote(edge.dst_node_key)} "
                f"[label={self._quote(edge.label)}, color={self._quote(edge.color)}, "
                f"penwidth={edge.width:.2f}];"
            )
        lines.append("}")
        return "\n".join(lines) + "\n"

    def write_dot(self, graph: DisplayGraph, path: str | Path) -> Path:
        """Write DOT output and return the path."""
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(self.to_dot(graph), encoding="utf-8")
        return output

    def write_svg(self, graph: DisplayGraph, path: str | Path) -> Path:
        """Write SVG output using Graphviz when available, otherwise fallback."""
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        dot_bin = shutil.which("dot")
        if dot_bin:
            dot_text = self.to_dot(graph)
            subprocess.run(
                [dot_bin, "-Tsvg", "-o", str(output)],
                input=dot_text,
                text=True,
                check=True,
            )
        else:
            output.write_text(self._fallback_svg(graph), encoding="utf-8")
        return output

    def _fallback_svg(self, graph: DisplayGraph) -> str:
        """Return a simple dependency-free SVG listing selected edges."""
        row_height = 34
        width = 1200
        height = max(120, 80 + row_height * max(len(graph.edges), 1))
        lines = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
            '<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="8" refY="3" '
            'orient="auto" markerUnits="strokeWidth"><path d="M0,0 L0,6 L8,3 z" '
            'fill="#777"/></marker></defs>',
            '<rect width="100%" height="100%" fill="white"/>',
            '<text x="24" y="32" font-family="Arial" font-size="20" font-weight="bold">'
            "LTAM Authorization Graph</text>",
        ]
        for index, edge in enumerate(graph.edges):
            y = 70 + index * row_height
            lines.extend(self._fallback_edge_row(edge, y))
        if graph.omitted_edge_count:
            y = 82 + len(graph.edges) * row_height
            lines.append(
                f'<text x="24" y="{y}" font-family="Arial" font-size="13" fill="#666">'
                f"omitted edges: {graph.omitted_edge_count}</text>"
            )
        lines.append("</svg>")
        return "\n".join(lines)

    def _fallback_edge_row(self, edge: DisplayEdge, y: int) -> list[str]:
        """Return SVG snippets for one edge row."""
        src = html.escape(self._compact_label(edge.src_node_key))
        dst = html.escape(self._compact_label(edge.dst_node_key))
        label = html.escape(edge.edge_type)
        color = html.escape(edge.color)
        return [
            f'<circle cx="28" cy="{y - 5}" r="5" fill="{color}"/>',
            f'<text x="44" y="{y}" font-family="Arial" font-size="12">{src}</text>',
            f'<line x1="390" y1="{y - 5}" x2="480" y2="{y - 5}" stroke="{color}" '
            f'stroke-width="{edge.width:.2f}" marker-end="url(#arrow)"/>',
            f'<text x="500" y="{y}" font-family="Arial" font-size="12">{dst}</text>',
            f'<text x="850" y="{y}" font-family="Arial" font-size="12" fill="#555">'
            f"{label} N={edge.normal_count} V={edge.violation_count} "
            f"E={edge.evidence_count}</text>",
        ]

    def _compact_label(self, value: str) -> str:
        """Shorten a node key for fallback SVG display."""
        parts = value.split(":")
        if len(parts) >= 2:
            return f"{parts[0]}:{parts[1]}"
        return value[:80]

    def _quote(self, value: str) -> str:
        """Return a DOT-safe quoted string."""
        escaped = value.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
