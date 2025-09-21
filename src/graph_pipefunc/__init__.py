"""graph-pipefunc package.

NetworkX graph integration for pipefunc pipelines
"""

from __future__ import annotations

from graph_pipefunc._internal.cli import get_parser, main
from graph_pipefunc._core import GraphPipeline
from graph_pipefunc._operations import edgefunc, nodefunc, graphfunc

__all__: list[str] = [
    "get_parser",
    "main",
    "GraphPipeline",
    "edgefunc",
    "nodefunc",
    "graphfunc",
]
