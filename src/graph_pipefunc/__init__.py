"""graph-pipefunc package.

NetworkX graph integration for pipefunc pipelines
"""

from __future__ import annotations

from graph_pipefunc._internal.cli import get_parser, main
from graph_pipefunc._core import GraphPipeFunc, GraphPipeline
from graph_pipefunc._operations import edge_operation, node_operation, graph_operation

__all__: list[str] = [
    "get_parser",
    "main",
    "GraphPipeFunc",
    "GraphPipeline",
    "edge_operation",
    "node_operation",
    "graph_operation",
]
