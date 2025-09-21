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


def nodefunc(output_name: str) -> Callable[[Callable[..., Any]], PipeFunc]:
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
            """Process nodes with automatic context injection."""
            results = []
            func_sig = inspect.signature(func)

            # Get available context data from kwargs
            neighbors = kwargs.get("neighbors", {})
            degree = kwargs.get("degree", {})
            in_degree = kwargs.get("in_degree", {})
            out_degree = kwargs.get("out_degree", {})

            for node_index, (node_id, attrs) in enumerate(nodes):
                # Prepare per-node context
                node_context = {
                    "node_id": node_id,
                    "attrs": attrs,
                }

                # Auto-inject graph context if function signature requests it
                if "neighbors" in func_sig.parameters:
                    node_context["neighbors"] = neighbors.get(node_id, [])
                if "degree" in func_sig.parameters:
                    node_context["degree"] = degree.get(node_id, 0)
                if "in_degree" in func_sig.parameters:
                    node_context["in_degree"] = in_degree.get(node_id, 0)
                if "out_degree" in func_sig.parameters:
                    node_context["out_degree"] = out_degree.get(node_id, 0)

                # Add any cross-level dependencies from kwargs
                for param_name in func_sig.parameters:
                    if param_name in kwargs and param_name not in node_context:
                        # Handle both single values and node-indexed values
                        value = kwargs[param_name]
                        if isinstance(value, dict) and node_id in value:
                            node_context[param_name] = value[node_id]
                        elif isinstance(value, list) and len(value) == len(nodes):
                            # This is a node operation result - use the result for this node's index
                            node_context[param_name] = value[node_index]
                        elif not isinstance(value, (dict, list)):
                            node_context[param_name] = value

                # Call function with automatically resolved parameters
                filtered_context = {
                    k: v for k, v in node_context.items() if k in func_sig.parameters
                }
                result = func(**filtered_context)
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

        # Add all parameters from the user function signature to the enhanced processor
        # Node-specific context will be handled internally, but we need to declare them
        # so pipefunc passes them through
        for param_name, param in user_sig.parameters.items():
            if param_name not in {
                "node_id",
                "attrs",
            }:  # These are synthetic, not from pipefunc
                # Add parameter with default None to make it optional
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
