"""Decorators for graph operations."""

from __future__ import annotations

import inspect
from typing import Any
from collections.abc import Callable
from pipefunc import PipeFunc


def graphfunc(output_name: str) -> Callable[[Callable[..., Any]], PipeFunc]:
    """Decorator for graph-level operations.

    Creates a standard PipeFunc that operates on the entire graph.
    Follows pipefunc naming conventions.

    Parameters
    ----------
    output_name
        Name for the function output

    Returns
    -------
    Decorated function that can be used in a GraphPipeline

    Examples
    --------
    >>> @graphfunc(output_name="density")
    ... def compute_density(graph: nx.Graph) -> float:
    ...     return nx.density(graph)
    """

    def decorator(func: Callable[..., Any]) -> PipeFunc:
        pipefunc_obj = PipeFunc(func, output_name)
        pipefunc_obj._graph_level = "graph"  # Tag for cross-level detection
        return pipefunc_obj

    return decorator


def nodefunc(output_name: str, vectorized: bool = False) -> Callable[[Callable[..., Any]], PipeFunc]:
    """Decorator for node-level operations.

    Creates a standard PipeFunc that processes all nodes with automatic context injection.
    The user function operates on individual nodes with automatic parameter resolution.

    Parameters
    ----------
    output_name
        Name for the function output

    Returns
    -------
    Decorated function that can be used in a GraphPipeline

    Examples
    --------
    >>> @nodefunc(output_name="centrality")
    ... def compute_centrality(node_id, attrs, neighbors, degree) -> float:
    ...     return len(neighbors) * degree * attrs.get("weight", 1.0)
    """

    def decorator(func: Callable[..., Any]) -> PipeFunc:
        def enhanced_node_processor(
            nodes: list[tuple[Any, dict]], **kwargs
        ) -> list[Any]:
            """Process nodes with simplified attribute-based signatures."""
            func_sig = inspect.signature(func)

            # PANDAS VECTORIZATION SUPPORT
            if vectorized:
                return _process_nodes_vectorized(nodes, func, func_sig, kwargs)
            else:
                return _process_nodes_individual(nodes, func, func_sig, kwargs)

        def _process_nodes_vectorized(nodes, func, func_sig, kwargs):
            """Process nodes using pandas DataFrame for vectorization."""
            import pandas as pd

            # GRAPH TRANSFORMATION SUPPORT: Check if function wants a specific graph
            # Look for any parameter that might be a graph (could be 'graph', 'failed_graph', etc.)
            target_graph = None
            for param_name in func_sig.parameters:
                if param_name in kwargs:
                    potential_graph = kwargs[param_name]
                    # Check if this looks like a NetworkX graph
                    if hasattr(potential_graph, 'nodes') and hasattr(potential_graph, 'edges'):
                        target_graph = potential_graph
                        break

            if target_graph is not None:
                # Extract nodes from the specified graph instead of using provided nodes
                nodes = list(target_graph.nodes(data=True))

                # Also update graph context to match the target graph
                graph_context = {
                    "neighbors": {node: list(target_graph.neighbors(node)) for node in target_graph.nodes()},
                    "degree": dict(target_graph.degree()),
                    "in_degree": dict(target_graph.in_degree()) if target_graph.is_directed() else dict(target_graph.degree()),
                    "out_degree": dict(target_graph.out_degree()) if target_graph.is_directed() else dict(target_graph.degree()),
                }
            else:
                # Use original graph context (from kwargs or default)
                graph_context = {
                    "neighbors": kwargs.get("neighbors", {}),
                    "degree": kwargs.get("degree", {}),
                    "in_degree": kwargs.get("in_degree", {}),
                    "out_degree": kwargs.get("out_degree", {}),
                }

            # Convert nodes to DataFrame
            node_data = []
            for node_id, attrs in nodes:
                row = {"node_id": node_id, **attrs}

                # Add graph context
                if node_id in graph_context["neighbors"]:
                    row["neighbors"] = graph_context["neighbors"][node_id]
                if node_id in graph_context["degree"]:
                    row["degree"] = graph_context["degree"][node_id]
                    row["in_degree"] = graph_context["in_degree"][node_id]
                    row["out_degree"] = graph_context["out_degree"][node_id]

                # Add cross-level dependencies
                for param_name, value in kwargs.items():
                    if param_name not in row and param_name not in {'nodes'}:
                        if isinstance(value, dict) and node_id in value:
                            row[param_name] = value[node_id]
                        elif not isinstance(value, (dict, list)) and not hasattr(value, 'nodes'):
                            row[param_name] = value

                node_data.append(row)

            node_df = pd.DataFrame(node_data)

            # Call function with DataFrame and any additional parameters
            # Filter kwargs to only include parameters the function expects
            func_kwargs = {}
            for param_name in func_sig.parameters:
                if param_name != "node_df" and param_name in kwargs:
                    func_kwargs[param_name] = kwargs[param_name]

            result = func(node_df, **func_kwargs)

            # Ensure result is a list
            if hasattr(result, 'tolist'):
                return result.tolist()
            elif isinstance(result, list):
                return result
            else:
                return [result] * len(nodes)

        def _process_nodes_individual(nodes, func, func_sig, kwargs):
            """Process nodes individually (original logic)."""
            results = []

            # GRAPH TRANSFORMATION SUPPORT: Check if function wants a specific graph
            # Look for any parameter that might be a graph (could be 'graph', 'failed_graph', etc.)
            target_graph = None
            for param_name in func_sig.parameters:
                if param_name in kwargs:
                    potential_graph = kwargs[param_name]
                    # Check if this looks like a NetworkX graph
                    if hasattr(potential_graph, 'nodes') and hasattr(potential_graph, 'edges'):
                        target_graph = potential_graph
                        break

            if target_graph is not None:
                # Extract nodes from the specified graph instead of using provided nodes
                nodes = list(target_graph.nodes(data=True))

                # Also update graph context to match the target graph
                graph_context = {
                    "neighbors": {node: list(target_graph.neighbors(node)) for node in target_graph.nodes()},
                    "degree": dict(target_graph.degree()),
                    "in_degree": dict(target_graph.in_degree()) if target_graph.is_directed() else dict(target_graph.degree()),
                    "out_degree": dict(target_graph.out_degree()) if target_graph.is_directed() else dict(target_graph.degree()),
                }
            else:
                # Use original graph context (from kwargs or default)
                graph_context = {
                    "neighbors": kwargs.get("neighbors", {}),
                    "degree": kwargs.get("degree", {}),
                    "in_degree": kwargs.get("in_degree", {}),
                    "out_degree": kwargs.get("out_degree", {}),
                }

            for node_index, (node_id, attrs) in enumerate(nodes):
                # Start with empty context for this node
                node_context = {}

                # BACKWARD COMPATIBILITY: Detect old vs new API style
                # Old style: has "node_id" parameter → use (node_id, [attrs], neighbors, ...) style
                # New style: no "node_id" parameter → use direct attribute names (wtp_value, is_failed, ...)
                using_old_style = "node_id" in func_sig.parameters

                # CORE ENHANCEMENT: Extract parameters based on API style
                for param_name in func_sig.parameters:
                    value = None

                    if using_old_style:
                        # OLD API STYLE: (node_id, attrs, neighbors, density, ...)
                        if param_name == "node_id":
                            value = node_id
                        elif param_name == "attrs":
                            value = attrs
                        elif param_name in graph_context:
                            # Graph context (neighbors, degree, etc.)
                            context_dict = graph_context[param_name]
                            value = context_dict.get(node_id, [] if param_name == "neighbors" else 0)
                        elif param_name in kwargs:
                            # Cross-level dependencies
                            kwarg_value = kwargs[param_name]
                            if isinstance(kwarg_value, dict) and node_id in kwarg_value:
                                value = kwarg_value[node_id]
                            elif isinstance(kwarg_value, list) and len(kwarg_value) == len(nodes):
                                value = kwarg_value[node_index]
                            elif not isinstance(kwarg_value, (dict, list)):
                                value = kwarg_value
                    else:
                        # NEW API STYLE: (wtp_value, is_failed, density, neighbors, ...)
                        # 1. Try node attributes first (the main enhancement!)
                        if param_name in attrs:
                            value = attrs[param_name]
                        # 2. Try graph context (neighbors, degree, etc.)
                        elif param_name in graph_context:
                            context_dict = graph_context[param_name]
                            value = context_dict.get(node_id, [] if param_name == "neighbors" else 0)
                        # 3. Try cross-level dependencies from kwargs
                        elif param_name in kwargs:
                            kwarg_value = kwargs[param_name]
                            if isinstance(kwarg_value, dict) and node_id in kwarg_value:
                                value = kwarg_value[node_id]
                            elif isinstance(kwarg_value, list) and len(kwarg_value) == len(nodes):
                                value = kwarg_value[node_index]
                            elif not isinstance(kwarg_value, (dict, list)):
                                value = kwarg_value

                    # Store resolved parameter value
                    if value is not None or param_name in func_sig.parameters:
                        node_context[param_name] = value

                # Call function with resolved parameters
                result = func(**node_context)
                results.append(result)

            return results

        # Preserve original function metadata and create proper signature
        enhanced_node_processor.__name__ = func.__name__
        enhanced_node_processor.__doc__ = func.__doc__

        # Create signature that includes 'nodes' and all user function dependencies
        import inspect
        from inspect import Parameter, Signature

        # Get the user function's parameters to understand dependencies
        user_sig = inspect.signature(func)

        # Create parameters for the enhanced processor
        enhanced_params = [
            Parameter(
                "nodes",
                Parameter.POSITIONAL_OR_KEYWORD,
                annotation=list[tuple[Any, dict]],
            )
        ]

        if vectorized:
            # VECTORIZED API: Include all parameters except the DataFrame parameter
            # This ensures dependencies like failed_graph are properly detected
            for param_name, param in user_sig.parameters.items():
                # Skip the main DataFrame parameter but include all dependencies
                if param_name not in {"node_df"}:
                    enhanced_params.append(
                        Parameter(
                            param_name,
                            Parameter.POSITIONAL_OR_KEYWORD,
                            default=None,
                            annotation=param.annotation
                            if param.annotation != param.empty
                            else Any,
                        )
                    )
        else:
            # NON-VECTORIZED API: Handle individual node processing
            # Detect if using old API style by checking for "node_id" parameter
            using_old_api_style = "node_id" in user_sig.parameters

            # For signature generation, we need to distinguish:
            # 1. Old API style: Keep all parameters including neighbors, degree, etc.
            # 2. New API style: Only keep cross-level dependencies, not node attributes

            if using_old_api_style:
                # OLD API: Keep all parameters except synthetic ones
                internal_params = {"node_id", "attrs"}  # Only synthetic params are internal
            else:
                # NEW API: Graph context handled internally, only cross-level deps need signature
                internal_params = {
                    "node_id", "attrs",  # Synthetic parameters
                    "neighbors", "degree", "in_degree", "out_degree",  # Graph context
                    # Note: node attributes will be detected dynamically from node data
                }

            for param_name, param in user_sig.parameters.items():
                if param_name not in internal_params:
                    # Declare this parameter in signature so pipefunc passes it through
                    enhanced_params.append(
                        Parameter(
                            param_name,
                            Parameter.POSITIONAL_OR_KEYWORD,
                            default=None,
                            annotation=param.annotation
                            if param.annotation != param.empty
                            else Any,
                        )
                    )

        new_signature = Signature(enhanced_params)
        enhanced_node_processor.__signature__ = new_signature
        enhanced_node_processor.__annotations__ = {"nodes": list[tuple[Any, dict]]}

        pipefunc_obj = PipeFunc(enhanced_node_processor, output_name)
        pipefunc_obj._graph_level = "node"  # Tag for cross-level detection
        return pipefunc_obj

    return decorator


def edgefunc(output_name: str) -> Callable[[Callable[..., Any]], PipeFunc]:
    """Decorator for edge-level operations.

    Creates a standard PipeFunc that processes all edges with automatic context injection.
    The user function operates on individual edges with automatic parameter resolution.
    Follows pipefunc naming conventions.

    Parameters
    ----------
    output_name
        Name for the function output

    Returns
    -------
    Decorated function that can be used in a GraphPipeline

    Examples
    --------
    >>> @edgefunc(output_name="flow")
    ... def compute_flow(u, v, attrs, u_centrality, v_centrality) -> float:
    ...     return attrs.get("capacity", 1.0) * (u_centrality + v_centrality)
    """

    def decorator(func: Callable[..., Any]) -> PipeFunc:
        def enhanced_edge_processor(
            edges: list[tuple[Any, Any, dict]], **kwargs
        ) -> list[Any]:
            """Process edges with automatic context injection."""
            results = []
            func_sig = inspect.signature(func)

            for u, v, attrs in edges:
                # Prepare per-edge context
                edge_context = {
                    "u": u,
                    "v": v,
                    "attrs": attrs,
                }

                # Add any cross-level dependencies from kwargs
                for param_name in func_sig.parameters:
                    if param_name in kwargs and param_name not in edge_context:
                        value = kwargs[param_name]

                        # Handle node-specific values for edge endpoints
                        if isinstance(value, dict):
                            if param_name.endswith("_u") or param_name.startswith("u_"):
                                edge_context[param_name] = value.get(u)
                            elif param_name.endswith("_v") or param_name.startswith(
                                "v_"
                            ):
                                edge_context[param_name] = value.get(v)
                            elif u in value and v in value:
                                # If both endpoints have values, function decides how to use them
                                edge_context[f"u_{param_name}"] = value.get(u)
                                edge_context[f"v_{param_name}"] = value.get(v)
                        elif not isinstance(value, (dict, list)):
                            edge_context[param_name] = value

                # Special handling for node-specific parameter naming pattern
                # Check for parameters like "u_centrality", "v_centrality", etc.
                for param_name in func_sig.parameters:
                    if param_name.startswith("u_") or param_name.startswith("v_"):
                        if param_name not in edge_context:
                            base_param = param_name[2:]  # Remove "u_" or "v_" prefix

                            # First try to find {base_param}_by_node in kwargs
                            by_node_param = f"{base_param}_by_node"
                            if by_node_param in kwargs:
                                node_dict = kwargs[by_node_param]
                                if isinstance(node_dict, dict):
                                    if param_name.startswith("u_"):
                                        edge_context[param_name] = node_dict.get(u)
                                    elif param_name.startswith("v_"):
                                        edge_context[param_name] = node_dict.get(v)

                            # If not found, try to extract from the base parameter list + nodes mapping
                            elif base_param in kwargs and isinstance(
                                kwargs[base_param], list
                            ):
                                # This is a list result from a node operation
                                # Create a node_id -> value mapping on the fly using 'nodes' from kwargs
                                if "nodes" in kwargs:
                                    nodes_list = kwargs["nodes"]
                                    values_list = kwargs[base_param]
                                    if len(nodes_list) == len(values_list):
                                        # Create mapping
                                        node_to_value = {
                                            node_id: val
                                            for (node_id, _), val in zip(
                                                nodes_list, values_list
                                            )
                                        }
                                        if param_name.startswith("u_"):
                                            edge_context[param_name] = (
                                                node_to_value.get(u)
                                            )
                                        elif param_name.startswith("v_"):
                                            edge_context[param_name] = (
                                                node_to_value.get(v)
                                            )

                # Call function with automatically resolved parameters
                filtered_context = {
                    k: v for k, v in edge_context.items() if k in func_sig.parameters
                }
                result = func(**filtered_context)
                results.append(result)

            return results

        # Preserve original function metadata and create proper signature
        enhanced_edge_processor.__name__ = func.__name__
        enhanced_edge_processor.__doc__ = func.__doc__

        # Create signature that includes 'edges' and all user function dependencies
        from inspect import Parameter, Signature

        # Get the user function's parameters to understand dependencies
        user_sig = inspect.signature(func)

        # Create parameters for the enhanced processor
        enhanced_params = [
            Parameter(
                "edges",
                Parameter.POSITIONAL_OR_KEYWORD,
                annotation=list[tuple[Any, Any, dict]],
            ),
            Parameter(
                "nodes",
                Parameter.POSITIONAL_OR_KEYWORD,
                default=None,
                annotation=list[tuple[Any, dict]],
            ),  # Needed for node-to-index mapping
        ]

        # Add parameters from the user function signature to the enhanced processor
        # But skip parameters with u_ and v_ prefixes - we'll resolve those internally
        for param_name, param in user_sig.parameters.items():
            if param_name not in {
                "u",
                "v",
                "attrs",
            }:  # These are synthetic, not from pipefunc
                # Skip u_ and v_ prefixed parameters - these will be resolved internally
                if not (param_name.startswith("u_") or param_name.startswith("v_")):
                    # Add the base parameter that this edge function depends on
                    enhanced_params.append(
                        Parameter(
                            param_name,
                            Parameter.POSITIONAL_OR_KEYWORD,
                            default=None,
                            annotation=param.annotation
                            if param.annotation != param.empty
                            else Any,
                        )
                    )
                else:
                    # For u_ and v_ prefixed parameters, add the base parameter instead
                    base_param = param_name[2:]  # Remove u_ or v_ prefix
                    if not any(p.name == base_param for p in enhanced_params):
                        enhanced_params.append(
                            Parameter(
                                base_param,
                                Parameter.POSITIONAL_OR_KEYWORD,
                                default=None,
                                annotation=param.annotation
                                if param.annotation != param.empty
                                else Any,
                            )
                        )

        new_signature = Signature(enhanced_params)
        enhanced_edge_processor.__signature__ = new_signature
        enhanced_edge_processor.__annotations__ = {"edges": list[tuple[Any, Any, dict]]}

        pipefunc_obj = PipeFunc(enhanced_edge_processor, output_name)
        pipefunc_obj._graph_level = "edge"  # Tag for cross-level detection
        return pipefunc_obj

    return decorator
