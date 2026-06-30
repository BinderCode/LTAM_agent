"""Cytoscape.js renderer for LTAM authorization graphs.

This module renders a DisplayGraph into a standalone HTML page backed by
Cytoscape.js. It belongs to the visualization layer only: it does not update
the authorization graph, read raw trace tables, or make security decisions.
"""

from __future__ import annotations

import html
import json
from pathlib import Path

from ltam.visualization.graph_export import DisplayEdge, DisplayGraph, DisplayNode


CYTOSCAPE_CDN = "https://unpkg.com/cytoscape@3.30.4/dist/cytoscape.min.js"


class CytoscapeGraphRenderer:
    """Render DisplayGraph objects as pan/zoom interactive HTML."""

    def to_html(
        self,
        graph: DisplayGraph,
        title: str = "LTAM Interactive Authorization Graph",
    ) -> str:
        """Return a standalone Cytoscape.js HTML document."""
        elements_json = self._json_for_script(self._elements(graph))
        edge_types_json = self._json_for_script(sorted({edge.edge_type for edge in graph.edges}))
        title_text = html.escape(title)
        return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>{title_text}</title>
  <script src="{CYTOSCAPE_CDN}"></script>
  <style>{self._css()}</style>
</head>
<body>
  <header class="topbar">
    <div>
      <h1>{title_text}</h1>
      <p>nodes: {len(graph.nodes)} · edges: {len(graph.edges)} · omitted: {graph.omitted_edge_count}</p>
    </div>
    <div class="actions">
      <button type="button" id="fitBtn">Fit</button>
      <button type="button" id="clearBtn">Clear</button>
    </div>
  </header>
  <main class="workspace">
    <aside class="controls">
      <label>布局
        <select id="layoutSelect">
          <option value="cose">force / 聚类</option>
          <option value="breadthfirst">layered / 分层</option>
          <option value="circle">circle / 环形</option>
          <option value="grid">grid / 网格</option>
        </select>
      </label>
      <label>边类型
        <select id="edgeTypeSelect">
          <option value="all">all</option>
        </select>
      </label>
      <label>风险过滤
        <select id="riskSelect">
          <option value="all">all</option>
          <option value="risk">risk only</option>
          <option value="normal">normal only</option>
        </select>
      </label>
      <label>搜索
        <input id="searchInput" type="search" placeholder="agent/action/resource/risk">
      </label>
      <section class="stats">
        <h2>当前视图</h2>
        <p id="statsText">loading...</p>
      </section>
      <section class="legend">
        <h2>图例</h2>
        <p><span class="line red"></span> 存在 violation 的边</p>
        <p><span class="line blue"></span> 正常/稳定路径边</p>
        <p>点击节点或边可高亮邻域并查看详情。</p>
      </section>
    </aside>
    <section class="graph-shell">
      <div id="loadError" class="load-error" hidden>
        Cytoscape.js 没有加载成功。请确认本地浏览器可以访问 unpkg CDN，
        或把该页面放到能联网的环境中打开。
      </div>
      <div id="cy"></div>
    </section>
    <aside class="details">
      <h2 id="detailsTitle">Details</h2>
      <pre id="detailsBody">点击节点或边查看 ActionToken 图节点、边权重和证据计数。</pre>
    </aside>
  </main>
  <script>
const LTAM_ELEMENTS = {elements_json};
const LTAM_EDGE_TYPES = {edge_types_json};
{self._javascript()}
  </script>
</body>
</html>
"""

    def write_html(
        self,
        graph: DisplayGraph,
        path: str | Path,
        title: str = "LTAM Interactive Authorization Graph",
    ) -> Path:
        """Write interactive HTML output and return the path."""
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(self.to_html(graph, title=title), encoding="utf-8")
        return output

    def _elements(self, graph: DisplayGraph) -> list[dict[str, object]]:
        """Return Cytoscape element dictionaries for nodes and edges."""
        elements: list[dict[str, object]] = []
        for node in sorted(graph.nodes.values(), key=lambda item: item.node_key):
            elements.append(self._node_element(node))
        for edge in graph.edges:
            elements.append(self._edge_element(edge, graph))
        return elements

    def _node_element(self, node: DisplayNode) -> dict[str, object]:
        """Return one Cytoscape node element."""
        return {
            "group": "nodes",
            "data": {
                "id": node.node_key,
                "label": self._shorten(node.label, 28),
                "full_label": node.label,
                "type": node.node_type,
                "node_key": node.node_key,
                "color": node.color,
            },
            "classes": f"node-{node.node_type}",
        }

    def _edge_element(self, edge: DisplayEdge, graph: DisplayGraph) -> dict[str, object]:
        """Return one Cytoscape edge element."""
        src = graph.nodes.get(edge.src_node_key)
        dst = graph.nodes.get(edge.dst_node_key)
        risk_class = "risk-edge" if edge.violation_count > 0 else "normal-edge"
        return {
            "group": "edges",
            "data": {
                "id": edge.edge_key,
                "source": edge.src_node_key,
                "target": edge.dst_node_key,
                "label": edge.edge_type,
                "type": edge.edge_type,
                "normal_count": edge.normal_count,
                "violation_count": edge.violation_count,
                "evidence_count": edge.evidence_count,
                "width": max(edge.width, 2.0),
                "color": edge.color,
                "source_label": src.label if src else edge.src_node_key,
                "target_label": dst.label if dst else edge.dst_node_key,
            },
            "classes": risk_class,
        }

    def _json_for_script(self, value: object) -> str:
        """Serialize JSON safely for embedding in a script tag."""
        text = json.dumps(value, ensure_ascii=False, sort_keys=True)
        return text.replace("</", "<\\/")

    def _shorten(self, value: str, limit: int) -> str:
        """Return a compact label for graph display."""
        if len(value) <= limit:
            return value
        return value[: max(limit - 1, 1)] + "…"

    def _css(self) -> str:
        """Return CSS for the interactive graph page."""
        return """
html, body { height: 100%; margin: 0; }
body { font-family: Arial, sans-serif; color: #18202f; background: #f5f7fb; }
.topbar { height: 76px; display: flex; justify-content: space-between; align-items: center; padding: 12px 18px; box-sizing: border-box; background: #fff; border-bottom: 1px solid #d8dee8; }
.topbar h1 { margin: 0 0 4px; font-size: 22px; }
.topbar p { margin: 0; color: #667085; font-size: 13px; }
.actions { display: flex; gap: 8px; }
.workspace { height: calc(100% - 76px); display: grid; grid-template-columns: 280px minmax(540px, 1fr) 340px; gap: 12px; padding: 12px; box-sizing: border-box; }
.controls, .details { overflow: auto; background: #fff; border: 1px solid #d8dee8; border-radius: 8px; padding: 14px; box-sizing: border-box; }
.controls label { display: grid; gap: 6px; margin-bottom: 14px; font-size: 13px; font-weight: 700; color: #344054; }
select, input { box-sizing: border-box; width: 100%; border: 1px solid #c7d0dc; border-radius: 6px; padding: 8px; font-size: 13px; background: #fff; }
button { border: 1px solid #bdc7d4; border-radius: 6px; background: #fff; padding: 8px 12px; cursor: pointer; font-weight: 700; }
button:hover { background: #eef4ff; border-color: #4a78b8; }
.graph-shell { position: relative; overflow: hidden; border: 1px solid #d8dee8; border-radius: 8px; background: #fff; }
#cy { width: 100%; height: 100%; min-height: 640px; }
.load-error { position: absolute; z-index: 3; inset: 14px; padding: 14px; border-radius: 8px; background: #fff3cd; border: 1px solid #e0ba55; color: #664d03; }
.details h2, .controls h2 { margin: 0 0 10px; font-size: 16px; }
.details pre { white-space: pre-wrap; word-break: break-word; line-height: 1.55; font-size: 12px; color: #263042; }
.stats, .legend { border-top: 1px solid #e5e8ef; padding-top: 12px; margin-top: 14px; color: #475467; font-size: 13px; }
.line { display: inline-block; width: 38px; height: 4px; border-radius: 4px; margin-right: 8px; vertical-align: middle; }
.line.red { background: #cc0000; }
.line.blue { background: #4a78b8; }
@media (max-width: 1100px) {
  .workspace { grid-template-columns: 240px minmax(420px, 1fr); }
  .details { grid-column: 1 / -1; max-height: 240px; }
}
"""

    def _javascript(self) -> str:
        """Return page JavaScript for Cytoscape rendering and controls."""
        return r"""
function escapeText(value) {
  return String(value ?? '').replace(/[&<>"']/g, (ch) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[ch]));
}

function initEdgeTypeSelect() {
  const select = document.getElementById('edgeTypeSelect');
  LTAM_EDGE_TYPES.forEach((type) => {
    const option = document.createElement('option');
    option.value = type;
    option.textContent = type;
    select.appendChild(option);
  });
}

function layoutOptions(name) {
  if (name === 'cose') {
    return {
      name: 'cose',
      animate: true,
      fit: true,
      padding: 48,
      idealEdgeLength: 150,
      nodeOverlap: 20,
      nodeRepulsion: 9000,
      gravity: 0.12,
      numIter: 1600
    };
  }
  if (name === 'breadthfirst') {
    return { name: 'breadthfirst', directed: true, animate: true, fit: true, padding: 48 };
  }
  return { name, animate: true, fit: true, padding: 48 };
}

function detailLines(data, keys) {
  return keys.map((key) => `${key}: ${data[key] ?? ''}`).join('\n');
}

function showDetails(title, body) {
  document.getElementById('detailsTitle').textContent = title;
  document.getElementById('detailsBody').textContent = body;
}

function elementMatchesQuery(ele, query) {
  if (!query) return true;
  const data = ele.data();
  return Object.values(data).some((value) => String(value ?? '').toLowerCase().includes(query));
}

function visibleElements(cy) {
  return cy.elements().filter((ele) => !ele.hasClass('hidden-by-filter'));
}

function updateStats(cy) {
  const visibleNodes = cy.nodes().filter((node) => !node.hasClass('hidden-by-filter')).length;
  const visibleEdges = cy.edges().filter((edge) => !edge.hasClass('hidden-by-filter')).length;
  document.getElementById('statsText').textContent =
    `${visibleNodes} visible nodes / ${visibleEdges} visible edges`;
}

function applyFilters(cy) {
  const edgeType = document.getElementById('edgeTypeSelect').value;
  const riskMode = document.getElementById('riskSelect').value;
  const query = document.getElementById('searchInput').value.trim().toLowerCase();

  cy.edges().forEach((edge) => {
    const data = edge.data();
    const typeOk = edgeType === 'all' || data.type === edgeType;
    const riskOk =
      riskMode === 'all' ||
      (riskMode === 'risk' && Number(data.violation_count) > 0) ||
      (riskMode === 'normal' && Number(data.violation_count) === 0);
    const queryOk =
      elementMatchesQuery(edge, query) ||
      elementMatchesQuery(edge.source(), query) ||
      elementMatchesQuery(edge.target(), query);
    edge.toggleClass('hidden-by-filter', !(typeOk && riskOk && queryOk));
  });

  cy.nodes().forEach((node) => {
    const hasVisibleEdge = node.connectedEdges().some((edge) => !edge.hasClass('hidden-by-filter'));
    const queryOk = query && elementMatchesQuery(node, query);
    node.toggleClass('hidden-by-filter', !(hasVisibleEdge || queryOk));
  });
  updateStats(cy);
}

function highlightNeighborhood(cy, collection) {
  cy.elements().removeClass('focused faded');
  cy.elements().addClass('faded');
  collection.removeClass('faded').addClass('focused');
}

function initGraph() {
  if (!window.cytoscape) {
    document.getElementById('loadError').hidden = false;
    return;
  }
  initEdgeTypeSelect();
  const cy = cytoscape({
    container: document.getElementById('cy'),
    elements: LTAM_ELEMENTS,
    wheelSensitivity: 0.18,
    minZoom: 0.08,
    maxZoom: 4,
    layout: layoutOptions('cose'),
    style: [
      {
        selector: 'node',
        style: {
          'shape': 'round-rectangle',
          'width': 'label',
          'height': 38,
          'padding': '12px',
          'background-color': 'data(color)',
          'border-color': '#667085',
          'border-width': 1,
          'label': 'data(label)',
          'font-size': 11,
          'font-weight': 700,
          'text-valign': 'center',
          'text-halign': 'center',
          'color': '#172033',
          'text-wrap': 'wrap',
          'text-max-width': 140
        }
      },
      {
        selector: 'edge',
        style: {
          'curve-style': 'bezier',
          'target-arrow-shape': 'triangle',
          'line-color': 'data(color)',
          'target-arrow-color': 'data(color)',
          'width': 'data(width)',
          'opacity': 0.76,
          'label': 'data(label)',
          'font-size': 8,
          'text-rotation': 'autorotate',
          'text-background-color': '#ffffff',
          'text-background-opacity': 0.82,
          'text-background-padding': 2,
          'color': '#475467'
        }
      },
      { selector: '.risk-edge', style: { 'line-color': '#cc0000', 'target-arrow-color': '#cc0000', 'opacity': 0.92 } },
      { selector: '.focused', style: { 'opacity': 1, 'border-width': 3, 'z-index': 999 } },
      { selector: '.faded', style: { 'opacity': 0.14 } },
      { selector: '.hidden-by-filter', style: { 'display': 'none' } }
    ]
  });

  cy.on('tap', 'node', (evt) => {
    const node = evt.target;
    highlightNeighborhood(cy, node.closedNeighborhood());
    showDetails(
      `Node: ${node.data('full_label')}`,
      detailLines(node.data(), ['type', 'full_label', 'node_key'])
    );
  });

  cy.on('tap', 'edge', (evt) => {
    const edge = evt.target;
    highlightNeighborhood(cy, edge.union(edge.source()).union(edge.target()));
    showDetails(
      `Edge: ${edge.data('type')}`,
      detailLines(edge.data(), [
        'type', 'source_label', 'target_label', 'normal_count',
        'violation_count', 'evidence_count', 'id'
      ])
    );
  });

  cy.on('tap', (evt) => {
    if (evt.target === cy) {
      cy.elements().removeClass('focused faded');
      showDetails('Details', '点击节点或边查看 ActionToken 图节点、边权重和证据计数。');
    }
  });

  ['edgeTypeSelect', 'riskSelect'].forEach((id) => {
    document.getElementById(id).addEventListener('change', () => applyFilters(cy));
  });
  document.getElementById('searchInput').addEventListener('input', () => applyFilters(cy));
  document.getElementById('layoutSelect').addEventListener('change', (evt) => {
    cy.layout(layoutOptions(evt.target.value)).run();
  });
  document.getElementById('fitBtn').addEventListener('click', () => cy.fit(visibleElements(cy), 48));
  document.getElementById('clearBtn').addEventListener('click', () => {
    cy.elements().removeClass('focused faded');
    document.getElementById('searchInput').value = '';
    document.getElementById('edgeTypeSelect').value = 'all';
    document.getElementById('riskSelect').value = 'all';
    applyFilters(cy);
    cy.layout(layoutOptions(document.getElementById('layoutSelect').value)).run();
  });

  applyFilters(cy);
  cy.ready(() => cy.fit(visibleElements(cy), 48));
}

window.addEventListener('DOMContentLoaded', initGraph);
"""
