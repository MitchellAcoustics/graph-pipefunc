"""graph-pipefunc package.

NetworkX graph integration for pipefunc pipelines
"""

from __future__ import annotations

from graph_pipefunc._internal.cli import get_parser, main

__all__: list[str] = ["get_parser", "main"]
