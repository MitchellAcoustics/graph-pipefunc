"""Core classes for graph-aware pipefunc operations."""

from __future__ import annotations

from typing import Any
import networkx as nx
from pipefunc import Pipeline


class GraphPipeline:
    """Pipeline for NetworkX graph processing.

    Provides a simple interface for running pipefunc pipelines on NetworkX graphs.
    Automatically extracts graph components (nodes, edges) and makes them available
    to pipeline functions.

    Example
    -------
    >>> @graph_operation(output_name="density")
    ... def compute_density(graph: nx.Graph) -> float:
    ...     return nx.density(graph)
    >>>
    >>> pipeline = GraphPipeline([compute_density])
    >>> result = pipeline.run_graph(karate_club_graph())
    """

    def __init__(self, functions, **kwargs):
        """Initialize GraphPipeline.

        Parameters
        ----------
        functions
            List of PipeFunc objects (created by @graph_operation, @node_operation, etc.)
        **kwargs
            Additional arguments passed to the underlying Pipeline
        """
        # Store the underlying pipeline
        self._pipeline = Pipeline(functions, **kwargs)

    def __getattribute__(self, name):
        """Transparently delegate all attributes to the underlying Pipeline.

        This makes GraphPipeline appear to inherit from Pipeline while using composition.
        Only intercepts our custom methods and handles methods that should return GraphPipeline.
        """
        # Always handle our custom methods directly
        if name in ('_pipeline', 'prepare_graph_data', 'run_graph', '__class__', '__dict__'):
            return super().__getattribute__(name)

        # Handle methods that should return a GraphPipeline instead of Pipeline
        if name == 'copy':
            def copy_wrapper(*args, **kwargs):
                pipeline = super(GraphPipeline, self).__getattribute__('_pipeline')
                copied_pipeline = pipeline.copy(*args, **kwargs)
                # Return a new GraphPipeline wrapping the copied pipeline
                new_graph_pipeline = GraphPipeline.__new__(GraphPipeline)
                new_graph_pipeline._pipeline = copied_pipeline
                return new_graph_pipeline
            return copy_wrapper

        # For everything else, try our pipeline first, then fall back to our own attributes
        try:
            pipeline = super().__getattribute__('_pipeline')
            return getattr(pipeline, name)
        except AttributeError:
            # If pipeline doesn't have it, check if we do
            return super().__getattribute__(name)

    def prepare_graph_data(self, graph: nx.Graph) -> dict[str, Any]:
        """Extract graph components for pipeline processing.

        Parameters
        ----------
        graph
            Input NetworkX graph

        Returns
        -------
        Dictionary containing graph and its components:
        - graph: Original graph
        - nodes: List of (node_id, attrs) tuples
        - edges: List of (u, v, attrs) tuples
        """
        return {
            "graph": graph,
            "nodes": list(graph.nodes(data=True)),
            "edges": list(graph.edges(data=True)),
        }

    def run_graph(
        self,
        graph: nx.Graph,
        output_name: str | tuple[str, ...] | list[str | tuple[str, ...]] | None = None,
        **kwargs: Any,
    ) -> Any:
        """Run the pipeline on a NetworkX graph.

        Parameters
        ----------
        graph
            Input NetworkX graph
        output_name
            Function output(s) to return. If None, returns all outputs.
        **kwargs
            Additional keyword arguments passed to pipeline functions

        Returns
        -------
        Function outputs as specified by output_name
        """
        # Extract graph components and merge with user kwargs
        graph_data = self.prepare_graph_data(graph)
        all_kwargs = {**graph_data, **kwargs}

        # Run the standard pipeline
        return self.run(
            output_name=output_name,
            kwargs=all_kwargs,
            allow_unused=True,  # Allow unused graph components
        )