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
            List of PipeFunc objects (created by @graphfunc, @nodefunc, @edgefunc)
        **kwargs
            Additional arguments passed to the underlying Pipeline
        """
        # Store the underlying pipeline
        self._pipeline = Pipeline(functions, **kwargs)
        # Storage for cross-level results and graph context
        self._graph_context = {}
        self._operation_results = {}

    def __getattribute__(self, name):
        """Transparently delegate all attributes to the underlying Pipeline.

        This makes GraphPipeline appear to inherit from Pipeline while using composition.
        Only intercepts our custom methods and handles methods that should return GraphPipeline.
        """
        # Always handle our custom methods directly
        if name in ('_pipeline', 'prepare_graph_data', 'run_graph', '__class__', '__dict__',
                   '_graph_context', '_operation_results', '_get_func_args', '_run', '_enhanced_run'):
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
        """Extract graph components and rich context for pipeline processing.

        Parameters
        ----------
        graph
            Input NetworkX graph

        Returns
        -------
        Dictionary containing graph, components, and rich context:
        - graph: Original graph
        - nodes: List of (node_id, attrs) tuples
        - edges: List of (u, v, attrs) tuples
        - Rich context: neighbors, degree, density, etc. available by parameter name
        """
        # Core graph data
        base_data = {
            "graph": graph,
            "nodes": list(graph.nodes(data=True)),
            "edges": list(graph.edges(data=True)),
        }

        # Store minimal context - graph computation will be done on-demand
        self._graph_context = {}

        return base_data

    def run_graph(
        self,
        graph: nx.Graph,
        output_name: str | tuple[str, ...] | list[str | tuple[str, ...]] | None = None,
        **kwargs: Any,
    ) -> Any:
        """Run the pipeline on a NetworkX graph with automatic dependency detection.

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
        # Clear previous results for fresh execution
        self._operation_results = {}

        # Extract graph components and rich context
        graph_data = self.prepare_graph_data(graph)
        all_kwargs = {**graph_data, **kwargs}

        # Run the pipeline with enhanced parameter resolution
        return self._enhanced_run(
            output_name=output_name,
            kwargs=all_kwargs,
        )

    def _get_func_args(self, func, flat_scope_kwargs, all_results, full_output, used_parameters):
        """Enhanced argument resolution with cross-level dependency support."""
        func_args = {}

        for arg in func.parameters:
            # Standard pipefunc resolution first (bound values)
            if arg in func._bound:
                value = func._bound[arg]
            # Standard pipefunc resolution (provided kwargs)
            elif arg in flat_scope_kwargs:
                value = flat_scope_kwargs[arg]
            # NEW: Rich graph context lookup
            elif arg in self._graph_context:
                value = self._graph_context[arg]
            # NEW: Compute common graph metrics on demand
            elif arg == "density" and "graph" in flat_scope_kwargs:
                value = nx.density(flat_scope_kwargs["graph"])
                self._graph_context[arg] = value  # Cache for future use
            elif arg == "neighbors" and "graph" in flat_scope_kwargs:
                # For node-level functions, provide per-node neighbors dict
                graph = flat_scope_kwargs["graph"]
                value = {node: list(graph.neighbors(node)) for node in graph.nodes()}
                self._graph_context[arg] = value
            elif arg == "degree" and "graph" in flat_scope_kwargs:
                # For node-level functions, provide per-node degree dict
                graph = flat_scope_kwargs["graph"]
                value = dict(graph.degree())
                self._graph_context[arg] = value
            elif arg == "in_degree" and "graph" in flat_scope_kwargs:
                graph = flat_scope_kwargs["graph"]
                value = dict(graph.in_degree()) if graph.is_directed() else dict(graph.degree())
                self._graph_context[arg] = value
            elif arg == "out_degree" and "graph" in flat_scope_kwargs:
                graph = flat_scope_kwargs["graph"]
                value = dict(graph.out_degree()) if graph.is_directed() else dict(graph.degree())
                self._graph_context[arg] = value
            # NEW: Cross-level operation results
            elif arg in self._operation_results:
                value = self._operation_results[arg]
            # NEW: Check for _by_node variants in operation results
            elif arg.endswith('_by_node') and arg in self._operation_results:
                value = self._operation_results[arg]
            # Standard pipefunc resolution (dependencies)
            elif arg in self._pipeline.output_to_func:
                value = self._run(arg, flat_scope_kwargs, all_results, full_output, used_parameters)
            # Standard pipefunc resolution (defaults)
            elif arg in self._pipeline.defaults:
                value = self._pipeline.defaults[arg]
            else:
                raise ValueError(f"Missing value for argument `{arg}` in `{func}`.")

            func_args[arg] = value
            used_parameters.add(arg)

        return func_args

    def _run(self, output_name, flat_scope_kwargs, all_results, full_output, used_parameters):
        """Enhanced execution with cross-level result storage."""
        # Check if already computed
        if output_name in all_results:
            return all_results[output_name]

        func = self._pipeline.output_to_func[output_name]

        # Get function arguments with enhanced resolution
        func_args = self._get_func_args(func, flat_scope_kwargs, all_results, full_output, used_parameters)

        # Execute function
        result = func(**func_args)

        # Store result
        all_results[output_name] = result

        # NEW: Store results for cross-level access
        if hasattr(func, '_graph_level'):
            self._operation_results[output_name] = result

            # For node operations, also store individual node results for edge operations
            if getattr(func, '_graph_level', None) == 'node' and isinstance(result, list):
                # Create node_id -> result mapping for easy lookup
                nodes = flat_scope_kwargs.get('nodes', [])
                if len(nodes) == len(result):
                    node_result_dict = {node_id: res for (node_id, _), res in zip(nodes, result)}
                    self._operation_results[f"{output_name}_by_node"] = node_result_dict

        return result

    def _enhanced_run(self, output_name, kwargs):
        """Enhanced run method that uses our parameter resolution."""
        # Use the underlying pipeline's run method but with our enhanced resolution
        # First, patch the _get_func_args method temporarily
        original_get_func_args = self._pipeline._get_func_args
        original_run = self._pipeline._run

        # Replace with our enhanced methods
        self._pipeline._get_func_args = self._get_func_args
        self._pipeline._run = self._run

        try:
            result = self._pipeline.run(
                output_name=output_name,
                kwargs=kwargs,
                allow_unused=True,
            )
        finally:
            # Restore original methods
            self._pipeline._get_func_args = original_get_func_args
            self._pipeline._run = original_run

        return result