"""HTML renderer for LTAM graph views.

This module renders exported graph structures into a standalone interactive
HTML page. The primary view is a set of relation-flow panels that avoid edge
crossing and use large labels; the full layered SVG remains available as an
optional overview. It does not expose raw trace contents by default.
"""

from __future__ import annotations

import html
from pathlib import Path

from ltam.visualization.graph_export import DisplayEdge, DisplayGraph, DisplayNode


NODE_TYPE_ORDER = [
    "task_type",
    "agent_role",
    "action_type",
    "resource_label",
    "destination_class",
    "path",
    "risk_event",
    "unknown",
]

NODE_WIDTH = 190
NODE_HEIGHT = 42
COLUMN_GAP = 250
ROW_GAP = 68
LEFT_PAD = 40
TOP_PAD = 82


class HtmlGraphRenderer:
    """Render DisplayGraph objects as standalone HTML."""

    def to_html(self, graph: DisplayGraph, title: str = "LTAM Authorization Graph") -> str:
        """Return a standalone HTML document for a display graph."""
        rows = "\n".join(self._edge_row(edge) for edge in graph.edges)
        node_rows = "\n".join(self._node_row(node) for node in graph.nodes.values())
        svg = self._interactive_svg(graph)
        flow_panels = self._flow_panels(graph)
        return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>{html.escape(title)}</title>
  <style>{self._css()}</style>
</head>
<body>
  <h1>{html.escape(title)}</h1>
  <section class="summary">
    <span>nodes: {len(graph.nodes)}</span>
    <span>edges: {len(graph.edges)}</span>
    <span>omitted edges: {graph.omitted_edge_count}</span>
  </section>
  <section class="toolbar">
    <button type="button" data-filter="all">All edges</button>
    <button type="button" data-filter="risk">Risk only</button>
    <button type="button" data-filter="normal">Normal only</button>
  </section>
  <h2>Relation Flow Panels</h2>
  <section class="flow-panels">{flow_panels}</section>
  <details class="overview-details">
    <summary>Layered overview graph</summary>
  <section class="viewer">
    <div class="graph-pane">{svg}</div>
    <aside class="details">
      <h2 id="details-title">Details</h2>
      <pre id="details-body">Click a node or edge to inspect its metadata.</pre>
    </aside>
  </section>
  </details>
  <h2>Edges Table</h2>
  <table>
    <thead>
      <tr>
        <th>Type</th><th>Source</th><th>Target</th>
        <th>Normal</th><th>Violation</th><th>Evidence</th>
      </tr>
    </thead>
    <tbody>{rows}</tbody>
  </table>
  <h2>Nodes</h2>
  <table>
    <thead><tr><th>Type</th><th>Label</th><th>Key</th></tr></thead>
    <tbody>{node_rows}</tbody>
  </table>
  <script>{self._javascript()}</script>
</body>
</html>
"""

    def write_html(
        self,
        graph: DisplayGraph,
        path: str | Path,
        title: str = "LTAM Authorization Graph",
    ) -> Path:
        """Write HTML output and return the path."""
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(self.to_html(graph, title=title), encoding="utf-8")
        return output

    def _edge_row(self, edge) -> str:
        """Return one HTML table row for a display edge."""
        row_class = "risk-row" if edge.violation_count > 0 else "normal-row"
        return (
            f"<tr class=\"{row_class}\">"
            f"<td><code>{html.escape(edge.edge_type)}</code></td>"
            f"<td><code>{html.escape(edge.src_node_key)}</code></td>"
            f"<td><code>{html.escape(edge.dst_node_key)}</code></td>"
            f"<td>{edge.normal_count}</td>"
            f"<td class=\"risk\">{edge.violation_count}</td>"
            f"<td>{edge.evidence_count}</td>"
            "</tr>"
        )

    def _node_row(self, node) -> str:
        """Return one HTML table row for a display node."""
        return (
            "<tr>"
            f"<td><span class=\"swatch\" style=\"background:{html.escape(node.color)}\"></span>"
            f"<code>{html.escape(node.node_type)}</code></td>"
            f"<td>{html.escape(node.label)}</td>"
            f"<td><code>{html.escape(node.node_key)}</code></td>"
            "</tr>"
        )

    def _flow_panels(self, graph: DisplayGraph) -> str:
        """Return relation-flow panels with large labels and no crossing lines."""
        grouped: dict[str, list[DisplayEdge]] = {}
        for edge in graph.edges:
            grouped.setdefault(edge.edge_type, []).append(edge)
        panels = []
        for edge_type, edges in sorted(grouped.items()):
            ranked = sorted(
                edges,
                key=lambda item: (
                    item.violation_count,
                    item.normal_count,
                    item.evidence_count,
                ),
                reverse=True,
            )
            panels.append(self._flow_panel(edge_type, ranked[:30], len(ranked)))
        return "\n".join(panels)

    def _flow_panel(self, edge_type: str, edges: list[DisplayEdge], total: int) -> str:
        """Return one relation panel for a single edge type."""
        rows = "\n".join(self._flow_row(edge) for edge in edges)
        hidden = max(total - len(edges), 0)
        hidden_note = f"<p class=\"panel-note\">hidden edges in this relation: {hidden}</p>" if hidden else ""
        return f"""<article class="flow-panel">
  <header>
    <h3>{html.escape(edge_type)}</h3>
    <span>{len(edges)} shown / {total} selected</span>
  </header>
  <div class="flow-rows">{rows}</div>
  {hidden_note}
</article>"""

    def _flow_row(self, edge: DisplayEdge) -> str:
        """Return one readable source-to-target edge row."""
        risk_class = "risk-flow" if edge.violation_count > 0 else "normal-flow"
        stroke_width = min(max(edge.width * 1.2, 3.0), 8.0)
        title = self._attr(f"Edge: {edge.edge_type}")
        detail = self._attr(
            f"type: {edge.edge_type}\n"
            f"source: {edge.src_node_key}\n"
            f"target: {edge.dst_node_key}\n"
            f"normal_count: {edge.normal_count}\n"
            f"violation_count: {edge.violation_count}\n"
            f"evidence_count: {edge.evidence_count}"
        )
        return f"""<button class="flow-row {risk_class}" data-title="{title}" data-detail="{detail}">
  <span class="flow-node">{html.escape(self._compact_node(edge.src_node_key))}</span>
  <span class="flow-line" style="--line-color:{html.escape(edge.color)}; --stroke-width:{stroke_width:.1f}px">
  </span>
  <span class="flow-node">{html.escape(self._compact_node(edge.dst_node_key))}</span>
  <span class="flow-counts">N={edge.normal_count} V={edge.violation_count} E={edge.evidence_count}</span>
</button>"""

    def _interactive_svg(self, graph: DisplayGraph) -> str:
        """Return an interactive SVG for selected graph edges and nodes."""
        positions = self._layout_nodes(graph)
        width, height = self._svg_size(positions)
        edge_svg = "\n".join(self._svg_edge(edge, positions) for edge in graph.edges)
        node_svg = "\n".join(
            self._svg_node(node, positions[node.node_key])
            for node in graph.nodes.values()
            if node.node_key in positions
        )
        return f"""<svg class="graph-svg" viewBox="0 0 {width} {height}" role="img">
  <defs>
    <marker id="arrow" markerWidth="8" markerHeight="8" refX="8" refY="3"
      orient="auto" markerUnits="strokeWidth">
      <path d="M0,0 L0,6 L8,3 z" fill="#777"></path>
    </marker>
  </defs>
  <rect x="0" y="0" width="{width}" height="{height}" fill="#fff"></rect>
  {self._svg_column_labels(positions)}
  <g class="edges">{edge_svg}</g>
  <g class="nodes">{node_svg}</g>
</svg>"""

    def _layout_nodes(self, graph: DisplayGraph) -> dict[str, tuple[int, int]]:
        """Lay out nodes in semantic columns and stable label order."""
        groups: dict[str, list[DisplayNode]] = {}
        for node in graph.nodes.values():
            groups.setdefault(node.node_type, []).append(node)
        ordered_types = [item for item in NODE_TYPE_ORDER if item in groups]
        ordered_types.extend(sorted(set(groups) - set(ordered_types)))
        positions: dict[str, tuple[int, int]] = {}
        for column, node_type in enumerate(ordered_types):
            nodes = sorted(groups[node_type], key=lambda item: item.label)
            for row, node in enumerate(nodes):
                x = LEFT_PAD + column * COLUMN_GAP
                y = TOP_PAD + row * ROW_GAP
                positions[node.node_key] = (x, y)
        return positions

    def _svg_size(self, positions: dict[str, tuple[int, int]]) -> tuple[int, int]:
        """Return SVG width and height from node positions."""
        if not positions:
            return 900, 240
        max_x = max(x for x, _ in positions.values())
        max_y = max(y for _, y in positions.values())
        return max_x + NODE_WIDTH + LEFT_PAD, max_y + NODE_HEIGHT + TOP_PAD

    def _svg_column_labels(self, positions: dict[str, tuple[int, int]]) -> str:
        """Return SVG labels above each semantic node column."""
        seen: dict[int, str] = {}
        for node_key, (x, _) in positions.items():
            seen.setdefault(x, node_key.split(":", 1)[0])
        labels = []
        for x, node_type in sorted(seen.items()):
            labels.append(
                f'<text x="{x}" y="38" class="column-label">{html.escape(node_type)}</text>'
            )
        return "\n".join(labels)

    def _svg_node(self, node: DisplayNode, position: tuple[int, int]) -> str:
        """Return SVG for one clickable display node."""
        x, y = position
        label = html.escape(self._shorten(node.label, 26))
        title = self._attr(f"Node: {node.label}")
        detail = self._attr(
            f"type: {node.node_type}\nlabel: {node.label}\nkey: {node.node_key}"
        )
        return f"""<g class="node" tabindex="0" data-title="{title}" data-detail="{detail}">
  <rect x="{x}" y="{y}" width="{NODE_WIDTH}" height="{NODE_HEIGHT}"
    rx="6" fill="{html.escape(node.color)}"></rect>
  <text x="{x + 10}" y="{y + 26}" class="node-label">{label}</text>
</g>"""

    def _svg_edge(self, edge: DisplayEdge, positions: dict[str, tuple[int, int]]) -> str:
        """Return SVG for one clickable display edge."""
        if edge.src_node_key not in positions or edge.dst_node_key not in positions:
            return ""
        path = self._edge_path(positions[edge.src_node_key], positions[edge.dst_node_key])
        edge_class = "edge risk-edge" if edge.violation_count > 0 else "edge normal-edge"
        title = self._attr(f"Edge: {edge.edge_type}")
        detail = self._attr(
            f"type: {edge.edge_type}\n"
            f"source: {edge.src_node_key}\n"
            f"target: {edge.dst_node_key}\n"
            f"normal_count: {edge.normal_count}\n"
            f"violation_count: {edge.violation_count}\n"
            f"evidence_count: {edge.evidence_count}"
        )
        return (
            f'<path class="{edge_class}" d="{path}" stroke="{html.escape(edge.color)}" '
            f'stroke-width="{edge.width:.2f}" data-title="{title}" '
            f'data-detail="{detail}" marker-end="url(#arrow)"></path>'
        )

    def _edge_path(self, src: tuple[int, int], dst: tuple[int, int]) -> str:
        """Return a cubic SVG path between two node boxes."""
        x1, y1 = src[0] + NODE_WIDTH, src[1] + NODE_HEIGHT // 2
        x2, y2 = dst[0], dst[1] + NODE_HEIGHT // 2
        if x2 <= x1:
            x2 = dst[0] + NODE_WIDTH
            mid = max(x1, x2) + 70
            return f"M{x1},{y1} C{mid},{y1} {mid},{y2} {x2},{y2}"
        mid = (x1 + x2) // 2
        return f"M{x1},{y1} C{mid},{y1} {mid},{y2} {x2},{y2}"

    def _javascript(self) -> str:
        """Return JavaScript for click details and edge filters."""
        return """
function showDetails(el) {
  const title = el.getAttribute('data-title') || 'Details';
  const detail = el.getAttribute('data-detail') || '';
  document.getElementById('details-title').textContent = title;
  document.getElementById('details-body').textContent = detail;
}
document.querySelectorAll('[data-title]').forEach((el) => {
  el.addEventListener('click', () => showDetails(el));
  el.addEventListener('keydown', (evt) => {
    if (evt.key === 'Enter' || evt.key === ' ') showDetails(el);
  });
});
document.querySelectorAll('[data-filter]').forEach((button) => {
  button.addEventListener('click', () => {
    const mode = button.getAttribute('data-filter');
    document.querySelectorAll('.edge').forEach((edge) => {
      const risk = edge.classList.contains('risk-edge');
      edge.classList.toggle('hidden', mode === 'risk' && !risk);
      edge.classList.toggle('hidden', mode === 'normal' && risk);
    });
    document.querySelectorAll('.flow-row, tbody tr').forEach((row) => {
      const risk = row.classList.contains('risk-flow') || row.classList.contains('risk-row');
      const normal = row.classList.contains('normal-flow') || row.classList.contains('normal-row');
      row.classList.toggle('hidden', mode === 'risk' && normal);
      row.classList.toggle('hidden', mode === 'normal' && risk);
    });
  });
});
"""

    def _css(self) -> str:
        """Return compact CSS for the standalone HTML page."""
        return """
body { font-family: Arial, sans-serif; margin: 24px; color: #222; }
h1 { font-size: 24px; margin-bottom: 8px; }
h2 { font-size: 18px; margin-top: 28px; }
.summary { display: flex; gap: 16px; margin: 12px 0 20px; color: #555; }
.toolbar { display: flex; gap: 8px; margin: 14px 0; }
button { border: 1px solid #c8d0d8; background: #f7f9fb; border-radius: 4px; padding: 6px 10px; cursor: pointer; }
.flow-panels { display: grid; grid-template-columns: repeat(auto-fit, minmax(520px, 1fr)); gap: 16px; margin-bottom: 24px; }
.flow-panel { border: 1px solid #d9dde3; border-radius: 8px; background: #fff; padding: 14px; }
.flow-panel header { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; margin-bottom: 12px; }
.flow-panel h3 { margin: 0; font-size: 18px; }
.flow-panel header span { color: #667085; font-size: 13px; }
.flow-rows { display: grid; gap: 8px; }
.flow-row { display: grid; grid-template-columns: minmax(150px, 1fr) 100px minmax(150px, 1fr) auto; align-items: center; gap: 10px; width: 100%; padding: 8px; border-radius: 7px; border: 1px solid #e0e4ea; background: #fafafa; text-align: left; }
.flow-row:hover, .flow-row:focus { border-color: #42526e; background: #f3f7fb; }
.flow-node { font-size: 15px; font-weight: 600; color: #172033; word-break: break-word; }
.flow-line { height: 30px; min-width: 110px; position: relative; opacity: 0.95; display: block; }
.flow-line::before { content: ""; position: absolute; left: 0; right: 18px; top: 50%; height: var(--stroke-width); transform: translateY(-50%); border-radius: 999px; background: var(--line-color); box-shadow: 0 0 0 1px rgba(255,255,255,0.75); }
.flow-line::after { content: ""; position: absolute; right: 5px; top: 50%; transform: translateY(-50%); border-left: 16px solid var(--line-color); border-top: 10px solid transparent; border-bottom: 10px solid transparent; filter: drop-shadow(0 0 1px rgba(0,0,0,0.25)); }
.flow-counts { font-size: 13px; color: #4b5563; white-space: nowrap; }
.risk-flow { background: #fff7f7; }
.normal-flow { background: #f8fbff; }
.panel-note { margin: 10px 0 0; color: #667085; font-size: 12px; }
.overview-details { margin: 12px 0 24px; }
.overview-details summary { cursor: pointer; color: #42526e; font-weight: 700; margin-bottom: 10px; }
.viewer { display: grid; grid-template-columns: minmax(720px, 1fr) 360px; gap: 16px; align-items: start; }
.graph-pane { border: 1px solid #d9dde3; border-radius: 6px; overflow: auto; max-height: 760px; background: #fff; }
.details { border: 1px solid #d9dde3; border-radius: 6px; padding: 12px; position: sticky; top: 16px; background: #fbfcfd; }
.details h2 { margin-top: 0; }
.details pre { white-space: pre-wrap; word-break: break-word; font-size: 12px; line-height: 1.5; }
.graph-svg { min-width: 100%; height: auto; }
.column-label { font-family: Arial, sans-serif; font-size: 14px; font-weight: 700; fill: #42526e; }
.node rect { stroke: #667085; stroke-width: 1; }
.node:hover rect, .node:focus rect { stroke: #111827; stroke-width: 2; }
.node-label { font-family: Arial, sans-serif; font-size: 12px; fill: #20242a; pointer-events: none; }
.edge { fill: none; opacity: 0.62; cursor: pointer; }
.edge:hover, .edge:focus { opacity: 1; }
.risk-edge { opacity: 0.82; }
.hidden { display: none; }
table { border-collapse: collapse; width: 100%; font-size: 13px; }
th, td { border: 1px solid #ddd; padding: 6px 8px; vertical-align: top; }
th { background: #f4f6f8; text-align: left; }
code { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
.risk { color: #b00020; font-weight: 600; }
.swatch { display: inline-block; width: 12px; height: 12px; margin-right: 6px; border: 1px solid #999; }
"""

    def _shorten(self, value: str, limit: int) -> str:
        """Return a compact label for SVG nodes."""
        if len(value) <= limit:
            return value
        return value[: max(limit - 1, 1)] + "..."

    def _attr(self, value: str) -> str:
        """Escape a string for safe HTML attribute use."""
        return html.escape(value, quote=True)

    def _compact_node(self, node_key: str) -> str:
        """Return a readable node label from a full node key."""
        parts = node_key.split(":")
        if len(parts) >= 2:
            return self._shorten(f"{parts[0]}:{parts[1]}", 34)
        return self._shorten(node_key, 34)
