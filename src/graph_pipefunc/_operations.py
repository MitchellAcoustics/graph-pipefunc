"""Decorators for graph operations."""

from __future__ import annotations

from typing import Any
from collections.abc import Callable
from pipefunc import PipeFunc


def graph_operation(output_name: str) -> Callable[[Callable[..., Any]], PipeFunc]:
    """Decorator for graph-level operations.

    Creates a standard PipeFunc that operates on the entire graph.

    Parameters
    ----------
    output_name
        Name for the function output

    Returns
    -------
    Decorated function that can be used in a GraphPipeline

    Examples
    --------
    >>> @graph_operation(output_name="density")
    ... def compute_density(graph: nx.Graph) -> float:
    ...     return nx.density(graph)
    """
    def decorator(func: Callable[..., Any]) -> PipeFunc:
        return PipeFunc(func, output_name)
    return decorator


def node_operation(output_name: str) -> Callable[[Callable[..., Any]], PipeFunc]:
    """Decorator for node-level operations.

    Creates a standard PipeFunc that processes all nodes and returns a list of results.
    The user function should operate on a single (node_id, attrs) pair.

    Parameters
    ----------
    output_name
        Name for the function output

    Returns
    -------
    Decorated function that can be used in a GraphPipeline

    Examples
    --------
    >>> @node_operation(output_name="centralities")
    ... def compute_centrality(node_id, node_attrs) -> float:
    ...     return node_attrs.get("importance", 1.0)
    """
    def decorator(func: Callable[..., Any]) -> PipeFunc:
        def node_processor(nodes: list[tuple[Any, dict]]) -> list[Any]:
            """Process all nodes using the user function."""
            return [func(node_id, attrs) for node_id, attrs in nodes]

        # Preserve original function metadata
        node_processor.__name__ = func.__name__
        node_processor.__doc__ = func.__doc__
        node_processor.__annotations__ = {"nodes": list[tuple[Any, dict]]}

        return PipeFunc(node_processor, output_name)
    return decorator


def edge_operation(output_name: str) -> Callable[[Callable[..., Any]], PipeFunc]:
    """Decorator for edge-level operations.

    Creates a standard PipeFunc that processes all edges and returns a list of results.
    The user function should operate on a single (u, v, attrs) tuple.

    Parameters
    ----------
    output_name
        Name for the function output

    Returns
    -------
    Decorated function that can be used in a GraphPipeline

    Examples
    --------
    >>> @edge_operation(output_name="weights")
    ... def normalize_weight(u, v, edge_attrs) -> float:
    ...     return edge_attrs.get("weight", 1.0) / 100.0
    """
    def decorator(func: Callable[..., Any]) -> PipeFunc:
        def edge_processor(edges: list[tuple[Any, Any, dict]]) -> list[Any]:
            """Process all edges using the user function."""
            return [func(u, v, attrs) for u, v, attrs in edges]

        # Preserve original function metadata
        edge_processor.__name__ = func.__name__
        edge_processor.__doc__ = func.__doc__
        edge_processor.__annotations__ = {"edges": list[tuple[Any, Any, dict]]}

        return PipeFunc(edge_processor, output_name)
    return decorator