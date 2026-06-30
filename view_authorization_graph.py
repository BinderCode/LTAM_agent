"""Run the LTAM authorization graph viewer from the project root.

This root-level entrypoint is for VSCode one-click execution. The implementation
stays in scripts/view_authorization_graph.py so command-line scripts remain
organized while this file remains easy to find under LTAM_agent/.
"""

from __future__ import annotations

import runpy
from pathlib import Path


def main() -> None:
    """Execute the graph viewer script stored under the LTAM scripts directory."""
    script_path = Path(__file__).resolve().parent / "scripts" / "view_authorization_graph.py"
    runpy.run_path(str(script_path), run_name="__main__")


if __name__ == "__main__":
    main()
