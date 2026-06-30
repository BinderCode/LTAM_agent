# figures

This directory stores rendered LTAM figures, such as authorization graph SVG,
DOT, PNG, or HTML outputs.

Current A2ASecBench graph views:

- `authorization_graph_mixed.svg`
- `authorization_graph_mixed_interactive.html`
- `authorization_graph_violation.svg`
- `authorization_graph_violation_interactive.html`
- `authorization_graph_path_risk.svg`
- `authorization_graph_path_risk_interactive.html`

Prefer the `*_interactive.html` files for manual inspection. They use
Cytoscape.js and support browser zoom/pan, dragging nodes, layout switching,
edge-type filtering, risk filtering, search, and click-to-highlight details.
The page loads Cytoscape.js from the public unpkg CDN, so the local browser
needs network access when opening the HTML file.

Regenerate:

```bash
cd /data/bz/multiagent/LTAM_agent
PYTHONPATH=/data/bz/multiagent/LTAM_agent/src \
  python scripts/render_authorization_graph.py --mode mixed --max-edges 120
PYTHONPATH=/data/bz/multiagent/LTAM_agent/src \
  python scripts/render_authorization_graph.py --mode violation --max-edges 120
PYTHONPATH=/data/bz/multiagent/LTAM_agent/src \
  python scripts/render_authorization_graph.py --mode path_risk --max-edges 80
```
