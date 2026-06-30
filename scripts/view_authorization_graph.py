"""Serve LTAM authorization graph figures for local browser viewing.

This script starts a small HTTP server for generated graph visualization files.
It is intended for VSCode Remote SSH: run the script on the server, forward the
printed port, and open the local URL in a browser.
"""

from __future__ import annotations

import argparse
import errno
import functools
import http.server
import json
import os
import socketserver
from pathlib import Path
from urllib.parse import quote


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FIGURE_DIR = PROJECT_ROOT / "data" / "reports" / "figures"
DEFAULT_FILE = "ltam_graph_dashboard.html"
DASHBOARD_FILE = "ltam_graph_dashboard.html"
DEFAULT_OPEN_FILE = "authorization_graph_mixed_interactive.html"
DEFAULT_PORT = 18765


class ReusableTCPServer(socketserver.ThreadingTCPServer):
    """Threaded TCP server that can reuse the same port after a quick restart."""

    allow_reuse_address = True


class FigureRequestHandler(http.server.SimpleHTTPRequestHandler):
    """HTTP handler that redirects the root path to the selected graph file."""

    def __init__(self, *args, default_file: str, **kwargs) -> None:
        """Create a handler with a default file for `/` requests."""
        self.default_file = default_file
        super().__init__(*args, **kwargs)

    def do_GET(self) -> None:
        """Serve static files and redirect `/` to the default figure."""
        if self.path in {"", "/"}:
            self.redirect_to_default()
            return
        super().do_GET()

    def do_HEAD(self) -> None:
        """Serve HEAD requests and redirect `/` to the default figure."""
        if self.path in {"", "/"}:
            self.redirect_to_default()
            return
        super().do_HEAD()

    def redirect_to_default(self) -> None:
        """Redirect the root path to the dashboard or selected figure file."""
        self.send_response(302)
        self.send_header("Location", "/" + quote(self.default_file))
        self.end_headers()

    def log_message(self, format: str, *args) -> None:
        """Print compact HTTP access logs."""
        print("[ltam-figures] " + format % args)


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Server bind host. Use 127.0.0.1 for SSH/VSCode port forwarding.",
    )
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Server port.")
    parser.add_argument(
        "--root",
        type=Path,
        default=DEFAULT_FIGURE_DIR,
        help="Directory containing generated HTML/SVG figure files.",
    )
    parser.add_argument(
        "--file",
        default=DEFAULT_FILE,
        help="Default HTML file to open when visiting the server root.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="Only list available HTML/SVG figures and exit.",
    )
    return parser.parse_args()


def ensure_localhost_no_proxy() -> None:
    """Make local graph-server requests bypass HTTP proxy settings."""
    required = ["127.0.0.1", "localhost"]
    for env_name in ("NO_PROXY", "no_proxy"):
        current = os.environ.get(env_name, "")
        entries = [item.strip() for item in current.split(",") if item.strip()]
        for item in required:
            if item not in entries:
                entries.append(item)
        os.environ[env_name] = ",".join(entries)


def list_figures(root: Path) -> list[Path]:
    """Return available visualization files below the figure directory."""
    if not root.exists():
        return []
    return sorted(
        path for path in root.rglob("*") if path.suffix.lower() in {".html", ".svg"}
    )


def list_dashboard_figures(root: Path) -> list[Path]:
    """Return HTML files shown in the dashboard selector."""
    return [
        path
        for path in sorted(root.rglob("*.html"))
        if path.name != DASHBOARD_FILE
    ]


def print_available_figures(root: Path) -> None:
    """Print HTML/SVG files that can be served."""
    figures = list_figures(root)
    if not figures:
        print(f"No HTML/SVG figures found in: {root}")
        return
    print(f"Available figures in {root}:")
    for path in figures:
        print(f"  - {path.relative_to(root)}")


def build_dashboard(root: Path) -> Path:
    """Generate the graph-selection dashboard HTML file."""
    root.mkdir(parents=True, exist_ok=True)
    records = [figure_record(root, path) for path in list_dashboard_figures(root)]
    records = [record for record in records if record is not None]
    default_open = default_dashboard_file(records)
    dashboard_path = root / DASHBOARD_FILE
    dashboard_path.write_text(
        dashboard_html(records, default_open),
        encoding="utf-8",
    )
    return dashboard_path


def default_dashboard_file(records: list[dict[str, str]]) -> str:
    """Return the default figure file opened inside the dashboard."""
    names = {record["file"] for record in records}
    if DEFAULT_OPEN_FILE in names:
        return DEFAULT_OPEN_FILE
    return records[0]["file"] if records else ""


def figure_record(root: Path, path: Path) -> dict[str, str] | None:
    """Return dashboard metadata for one HTML visualization file."""
    name = path.relative_to(root).as_posix()
    if name == DASHBOARD_FILE:
        return None
    group, label, badge = classify_figure(name)
    return {
        "file": name,
        "group": group,
        "label": label,
        "badge": badge,
    }


def classify_figure(name: str) -> tuple[str, str, str]:
    """Classify one visualization file into dashboard groups."""
    if name.startswith("aws_collab_normal/"):
        label = name.removeprefix("aws_collab_normal/").removesuffix(".html")
        label = label.replace("_interactive", " interactive")
        return "正常多 Agent 图：AWS Collaboration", label, "aws-normal"
    if name.startswith("magentic_one_template/"):
        label = name.removeprefix("magentic_one_template/").removesuffix(".html")
        label = label.replace("_interactive", " interactive")
        return "正常多 Agent 图：Magentic-One", label, "magentic-template"
    if name.startswith("personal_tau_bench_"):
        label = name.removeprefix("personal_tau_bench_").removesuffix(
            "_mixed_interactive.html"
        )
        return "个人图：tau-bench 真实用户", label, "real-user"
    if name.startswith("personal_a2asecbench_"):
        label = name.removeprefix("personal_a2asecbench_").removesuffix(
            "_mixed_interactive.html"
        )
        label = label.replace("synthetic_", "synthetic:")
        return "个人图：A2ASecBench 合成画像", label, "persona"
    if name.startswith("authorization_graph_"):
        label = name.removeprefix("authorization_graph_").removesuffix(".html")
        label = label.replace("_interactive", " interactive")
        return "全局图", label, "global"
    return "其他图", name, "other"


def dashboard_html(records: list[dict[str, str]], default_open: str) -> str:
    """Return a standalone graph dashboard page."""
    records_json = json.dumps(records, ensure_ascii=False).replace("</", "<\\/")
    default_json = json.dumps(default_open, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>LTAM Graph Dashboard</title>
  <style>{dashboard_css()}</style>
</head>
<body>
  <header class="topbar">
    <div>
      <h1>LTAM Graph Dashboard</h1>
      <p>选择全局授权图、真实用户个人图或合成画像图；右侧可直接缩放和查看图节点。</p>
    </div>
    <a id="openRaw" target="_blank" rel="noopener">新窗口打开当前图</a>
  </header>
  <main class="layout">
    <aside class="sidebar">
      <div class="search">
        <label for="searchInput">搜索用户 / 图类型</label>
        <input id="searchInput" type="search" placeholder="yusuf / synthetic / violation">
      </div>
      <div class="tabs">
        <button type="button" data-group="all" class="active">全部</button>
        <button type="button" data-group="全局图">全局</button>
        <button type="button" data-group="正常多 Agent 图：AWS Collaboration">AWS</button>
        <button type="button" data-group="正常多 Agent 图：Magentic-One">M1</button>
        <button type="button" data-group="个人图：tau-bench 真实用户">真实用户</button>
        <button type="button" data-group="个人图：A2ASecBench 合成画像">合成画像</button>
      </div>
      <section class="summary">
        <h2>当前统计</h2>
        <p id="summaryText">loading...</p>
      </section>
      <nav id="figureList" class="figure-list"></nav>
    </aside>
    <section class="viewer">
      <div class="viewer-title">
        <div>
          <h2 id="currentTitle">未选择</h2>
          <p id="currentMeta"></p>
        </div>
        <button type="button" id="reloadBtn">Reload</button>
      </div>
      <iframe id="graphFrame" title="LTAM graph viewer"></iframe>
    </section>
  </main>
  <script>
const FIGURES = {records_json};
const DEFAULT_OPEN = {default_json};
{dashboard_js()}
  </script>
</body>
</html>
"""


def dashboard_css() -> str:
    """Return CSS for the dashboard page."""
    return """
html, body { height: 100%; margin: 0; }
body { font-family: Arial, sans-serif; color: #18202f; background: #f4f6fa; }
.topbar { height: 82px; display: flex; justify-content: space-between; align-items: center; gap: 16px; padding: 14px 18px; box-sizing: border-box; background: #fff; border-bottom: 1px solid #d8dee8; }
.topbar h1 { margin: 0 0 4px; font-size: 22px; }
.topbar p { margin: 0; color: #667085; font-size: 13px; }
#openRaw { border: 1px solid #b8c4d6; border-radius: 6px; padding: 8px 12px; color: #174a89; text-decoration: none; font-weight: 700; background: #fff; white-space: nowrap; }
.layout { height: calc(100% - 82px); display: grid; grid-template-columns: 360px minmax(620px, 1fr); gap: 12px; padding: 12px; box-sizing: border-box; }
.sidebar, .viewer { background: #fff; border: 1px solid #d8dee8; border-radius: 8px; overflow: hidden; }
.sidebar { display: grid; grid-template-rows: auto auto auto 1fr; padding: 14px; box-sizing: border-box; }
.search label { display: block; font-size: 13px; font-weight: 700; color: #344054; margin-bottom: 6px; }
.search input { width: 100%; box-sizing: border-box; border: 1px solid #c7d0dc; border-radius: 6px; padding: 9px; font-size: 13px; }
.tabs { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin: 12px 0; }
.tabs button, #reloadBtn { border: 1px solid #bdc7d4; border-radius: 6px; background: #fff; padding: 8px 10px; cursor: pointer; font-weight: 700; }
.tabs button.active, .tabs button:hover, #reloadBtn:hover { background: #eef4ff; border-color: #4a78b8; color: #174a89; }
.summary { border-top: 1px solid #edf0f5; border-bottom: 1px solid #edf0f5; padding: 10px 0; margin-bottom: 10px; }
.summary h2 { margin: 0 0 6px; font-size: 15px; }
.summary p { margin: 0; color: #667085; font-size: 13px; line-height: 1.5; }
.figure-list { overflow: auto; padding-right: 4px; }
.group-title { margin: 14px 0 8px; color: #475467; font-size: 13px; font-weight: 800; }
.figure-item { width: 100%; text-align: left; display: grid; gap: 4px; border: 1px solid #e0e6ef; border-radius: 7px; background: #fff; padding: 9px; margin-bottom: 8px; cursor: pointer; }
.figure-item:hover, .figure-item.active { border-color: #4a78b8; background: #f2f7ff; }
.figure-item strong { font-size: 13px; color: #1d2739; word-break: break-word; }
.figure-item span { font-size: 12px; color: #667085; }
.badge { display: inline-block; width: fit-content; border-radius: 999px; padding: 2px 7px; font-size: 11px; font-weight: 700; }
.badge.global { background: #e8f1ff; color: #174a89; }
.badge.real-user { background: #e9f7ef; color: #1f7a43; }
.badge.persona { background: #fff4e5; color: #a25500; }
.badge.aws-normal { background: #e8fbff; color: #0c5b6b; }
.badge.magentic-template { background: #f0eaff; color: #5a33a3; }
.badge.other { background: #f0f0f0; color: #555; }
.viewer { display: grid; grid-template-rows: auto 1fr; }
.viewer-title { min-height: 58px; display: flex; justify-content: space-between; align-items: center; padding: 10px 14px; border-bottom: 1px solid #d8dee8; box-sizing: border-box; }
.viewer-title h2 { margin: 0 0 4px; font-size: 18px; }
.viewer-title p { margin: 0; color: #667085; font-size: 12px; }
iframe { width: 100%; height: 100%; border: 0; background: #fff; }
@media (max-width: 1100px) {
  .layout { grid-template-columns: 1fr; grid-template-rows: 420px minmax(620px, 1fr); }
}
"""


def dashboard_js() -> str:
    """Return JavaScript for dashboard filtering and iframe navigation."""
    return r"""
let activeGroup = 'all';
let activeFile = '';

function groupedFigures(figures) {
  const groups = new Map();
  figures.forEach((item) => {
    if (!groups.has(item.group)) groups.set(item.group, []);
    groups.get(item.group).push(item);
  });
  return groups;
}

function visibleFigures() {
  const query = document.getElementById('searchInput').value.trim().toLowerCase();
  return FIGURES.filter((item) => {
    const groupOk = activeGroup === 'all' || item.group === activeGroup;
    const text = `${item.group} ${item.label} ${item.file} ${item.badge}`.toLowerCase();
    return groupOk && (!query || text.includes(query));
  });
}

function renderList() {
  const list = document.getElementById('figureList');
  list.innerHTML = '';
  const visible = visibleFigures();
  const groups = groupedFigures(visible);
  for (const [group, items] of groups.entries()) {
    const title = document.createElement('div');
    title.className = 'group-title';
    title.textContent = `${group} (${items.length})`;
    list.appendChild(title);
    items.forEach((item) => list.appendChild(figureButton(item)));
  }
  if (!visible.length) {
    const empty = document.createElement('p');
    empty.textContent = '没有匹配的图。';
    list.appendChild(empty);
  }
  updateSummary(visible);
}

function figureButton(item) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = `figure-item ${item.file === activeFile ? 'active' : ''}`;
  button.innerHTML = `
    <strong>${escapeHtml(item.label)}</strong>
    <span>${escapeHtml(item.file)}</span>
    <span class="badge ${escapeHtml(item.badge)}">${escapeHtml(item.badge)}</span>
  `;
  button.addEventListener('click', () => openFigure(item.file));
  return button;
}

function openFigure(file) {
  activeFile = file;
  const item = FIGURES.find((entry) => entry.file === file);
  document.getElementById('graphFrame').src = file;
  document.getElementById('openRaw').href = file;
  document.getElementById('currentTitle').textContent = item ? item.label : file;
  document.getElementById('currentMeta').textContent = item ? `${item.group} · ${item.file}` : file;
  renderList();
}

function updateSummary(visible) {
  const total = FIGURES.length;
  const globalCount = FIGURES.filter((item) => item.group === '全局图').length;
  const awsCount = FIGURES.filter((item) => item.group === '正常多 Agent 图：AWS Collaboration').length;
  const m1Count = FIGURES.filter((item) => item.group === '正常多 Agent 图：Magentic-One').length;
  const realCount = FIGURES.filter((item) => item.group === '个人图：tau-bench 真实用户').length;
  const personaCount = FIGURES.filter((item) => item.group === '个人图：A2ASecBench 合成画像').length;
  document.getElementById('summaryText').textContent =
    `全部 ${total} 张；全局 ${globalCount} 张；AWS ${awsCount} 张；M1 ${m1Count} 张；真实用户 ${realCount} 张；合成画像 ${personaCount} 张；当前显示 ${visible.length} 张。`;
}

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, (ch) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[ch]));
}

function initTabs() {
  document.querySelectorAll('.tabs button').forEach((button) => {
    button.addEventListener('click', () => {
      activeGroup = button.dataset.group;
      document.querySelectorAll('.tabs button').forEach((item) => item.classList.remove('active'));
      button.classList.add('active');
      renderList();
    });
  });
}

function init() {
  initTabs();
  document.getElementById('searchInput').addEventListener('input', renderList);
  document.getElementById('reloadBtn').addEventListener('click', () => {
    if (activeFile) document.getElementById('graphFrame').src = activeFile;
  });
  renderList();
  const initial = FIGURES.find((item) => item.file === DEFAULT_OPEN) || FIGURES[0];
  if (initial) openFigure(initial.file);
}

init();
"""


def serve(root: Path, default_file: str, host: str, port: int) -> None:
    """Start a blocking HTTP server for the figure directory."""
    root = root.resolve()
    if not root.exists():
        raise FileNotFoundError(f"figure directory does not exist: {root}")
    build_dashboard(root)
    if not (root / default_file).exists():
        raise FileNotFoundError(f"default figure does not exist: {root / default_file}")

    handler = functools.partial(
        FigureRequestHandler,
        directory=str(root),
        default_file=default_file,
    )
    server, actual_port = open_server(host, port, handler)
    with server as httpd:
        local_url = f"http://127.0.0.1:{actual_port}/{quote(default_file)}"
        root_url = f"http://127.0.0.1:{actual_port}/"
        figure_count = len(list_figures(root))
        dashboard_count = len(list_dashboard_figures(root))
        print("LTAM authorization graph viewer is running.")
        if actual_port != port:
            print(f"Requested port {port} was busy; using port {actual_port}.")
        print(f"Figure root: {root}")
        print(f"Servable HTML/SVG files: {figure_count}; dashboard HTML files: {dashboard_count}")
        print(f"Proxy bypass: NO_PROXY={os.environ.get('NO_PROXY', '')}")
        print(f"Remote bind: http://{host}:{actual_port}/")
        print(f"Open after VSCode/SSH port forwarding: {local_url}")
        print(f"Root redirect URL: {root_url}")
        print("Press Ctrl+C to stop.")
        httpd.serve_forever()


def open_server(host: str, port: int, handler) -> tuple[ReusableTCPServer, int]:
    """Open a TCP server, trying nearby ports when the requested one is busy."""
    last_error: OSError | None = None
    for candidate in range(port, port + 50):
        try:
            return ReusableTCPServer((host, candidate), handler), candidate
        except OSError as exc:
            last_error = exc
            if exc.errno != errno.EADDRINUSE:
                raise
    raise OSError(f"no free port found from {port} to {port + 49}") from last_error


def main() -> None:
    """Run the figure server or list available files."""
    ensure_localhost_no_proxy()
    args = parse_args()
    if not args.root.exists():
        raise FileNotFoundError(f"figure directory does not exist: {args.root}")
    build_dashboard(args.root)
    if args.list:
        print_available_figures(args.root)
        return
    serve(args.root, args.file, args.host, args.port)


if __name__ == "__main__":
    main()
