"""Core classes for graph-aware pipefunc operations."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Generic, Literal, TypeVar
from collections.abc import Callable
from git import TYPE_CHECKING
import networkx as nx
from pipefunc import Pipeline, PipeFunc
from pipefunc.map import MapSpec

if TYPE_CHECKING:
    from pipefunc._pipeline._types import OUTPUT_TYPE

T = TypeVar("T", bound=Callable[..., Any])


class GraphPipeFunc(PipeFunc, Generic[T]):
    """PipeFunc extended for graph operations.

    This wraps a function to work at different levels of a graph:

    - 'graph': Operates on the entire graph.
    - 'node': Operates on individual nodes (can be parallelized).
    - 'edge': Operates on individual edges (can be parallelized).

    Parameters
    ----------
    func
        The original function to be wrapped.
    output_name
        The identifier for the output of the wrapped function.
        Provide a tuple of strings for multiple outputs.
    level
        Operation level - 'graph', 'node', or 'edge'.
    mapspec
        This is a specification for mapping that dictates how input values
        should be merged together. If ``None``, the default behavior is that the input directly
        maps to the output. See :class:`pipefunc.map.MapSpec` for details.
    **kwargs
        Additional keyword arguments passed to the base :class:`pipefunc.PipeFunc`.
    """

    def __init__(
        self,
        func: T,
        output_name: OUTPUT_TYPE,
        level: Literal["graph", "node", "edge"] = "graph",
        mapspec: str | MapSpec | None = None,
        **kwargs: Any,
    ):
        """Initialize GraphPipeFunc."""
        self._operation_level = level

        # Auto-generate mapspec for parallel operations:
        if mapspec is None and level != "graph":
            if level == "node":
                mapspec = "nodes[i] -> result[i]"
            elif level == "edge":
                mapspec = "edges[i, j] -> result[i, j]"

        super().__init__(func, output_name, mapspec=mapspec, **kwargs)


class GraphPipeline(Pipeline):
    """Pipeline extended for graph processing.

    Provides conveniences for working with networkx graphs in pipefunc.
    """

    def prepare_graph_data(self, graph: nx.Graph) -> dict[str, Any]:
        """Extract graph data for pipeline processing.

        Parameters
        ----------
        graph
            Input graph.

        Returns
        -------
        Dictionary with graph components suitable for pipeline
        """
        return {
            "graph": graph,
            "nodes": list(graph.nodes(data=True)),
            "edges": list(graph.edges(data=True)),
            "node_ids": list(graph.nodes()),
            "edge_ids": list(graph.edges()),
        }

    def run_graph(
        self,
        graph: nx.Graph,
        output_name: OUTPUT_TYPE | list[OUTPUT_TYPE],
        *,
        full_output: bool = False,
        kwargs: dict[str, Any],
        allow_unused: bool = False,
    ) -> Any:
        """Run the pipeline on a graph.

        Parameters
        ----------
        graph
            Input graph.
        output_name
            The identifier for the return value of the pipeline. Can be a single
            output name or a list of output names.
        full_output
            Whether to return the outputs of all function executions
            as a dictionary mapping function names to their return values.
        kwargs
            Keyword arguments to be passed to the pipeline functions.
        allow_unused
            Whether to allow unused keyword arguments. If ``False``, an error
            is raised if any keyword arguments are unused. If ``True``, unused
            keyword arguments are ignored.

        Returns
        -------
        A dictionary mapping function names to their return values
        if ``full_output`` is ``True``. Otherwise, the return value is the
        return value of the pipeline function specified by ``output_name``.
        If ``output_name`` is a list, the return value is a tuple of the
        return values of the pipeline functions.
        """
        graph_data = self.prepare_graph_data(graph)

        return self.run(
            output_name=output_name,
            full_output=full_output,
            kwargs={**graph_data, **kwargs},
            allow_unused=allow_unused,
        )

    def map_graph(
        self,
        graph: nx.Graph,
        run_folder: str | Path | None = None,
        output_names: set[OUTPUT_TYPE] | None = None,
        **kwargs,
    ) -> Any:
        """Run parallel map operations on graph.

        Parameters
        ----------
        graph
            Input graph.
        run_folder
            The folder to store the run information. If `None`, either a temporary folder
            is created or no folder is used, depending on whether the storage class
            requires serialization.
        output_names
            The output(s) to calculate. If `None`, the entire pipeline is run and
            all outputs are computed.

        Returns
        -------
        The result of the pipeline mapping.
        """
        graph_data = self.prepare_graph_data(graph)

        return self.map(
            inputs={**graph_data, **kwargs},
            run_folder=run_folder,
            output_names=output_names,
        )
