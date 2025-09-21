"""Decorators for graph operations."""

from functools import wraps
from typing import Any, TypeVar
from collections.abc import Callable
from pipefunc.map import MapSpec


from graph_pipefunc._core import GraphPipeFunc

from pipefunc._pipeline._types import OUTPUT_TYPE

T = TypeVar("T", bound=Callable[..., Any])


def graph_operation(
    output_name: OUTPUT_TYPE, **kwargs
) -> Callable[[Callable[..., Any]], GraphPipeFunc]:
    """Decorator for graph-level operations.

    Parameters
    ----------
    output_name
        The identifier for the output of the wrapped function.
        Provide a tuple of strings for multiple outputs.
    **kwargs
        Additional keyword arguments passed to the base :class:`pipefunc.PipeFunc`.
    """

    def decorator(f: Callable[..., Any]) -> GraphPipeFunc:
        return GraphPipeFunc(
            f,
            output_name,
            level="graph",
            **kwargs,
        )

    return decorator


def node_operation(
    output_name: OUTPUT_TYPE, mapspec: str | MapSpec | None = None, **kwargs
) -> Callable[[Callable[..., Any]], GraphPipeFunc]:
    """Decorator for node-level operations.

    Automatically sets up parallel processing across nodes.

    Parameters
    ----------
    output_name
        The identifier for the output of the wrapped function.
        Provide a tuple of strings for multiple outputs.
    mapspec
        This is a specification for mapping that dictates how input values
        should be merged together. If ``None``, the default behavior is that the input directly
        maps to the output. See :class:`pipefunc.map.MapSpec` for details.
    **kwargs
        Additional keyword arguments passed to the base :class:`pipefunc.PipeFunc`.
    """

    if mapspec is None:
        mapspec = f"nodes[i] -> {output_name}[i]"

    def decorator(f: Callable[..., Any]) -> GraphPipeFunc:
        @wraps(f)
        def wrapper(nodes: list[tuple[Any, dict]]) -> Any:
            # When mapped, receives single (node_id, attrs) tuple:
            node_id, attrs = nodes
            return f(node_id, attrs)

        return GraphPipeFunc(
            wrapper,
            output_name,
            level="node",
            mapspec=mapspec,
            **kwargs,
        )

    return decorator


def edge_operation(
    output_name: OUTPUT_TYPE, mapspec: str | MapSpec | None = None, **kwargs
) -> Callable[[Callable[..., Any]], GraphPipeFunc]:
    """Decorator for edge-level operations.

    Automatically sets up parallel processing across edges.

    Parameters
    ----------
    output_name
        The identifier for the output of the wrapped function.
        Provide a tuple of strings for multiple outputs.
    mapspec
        This is a specification for mapping that dictates how input values
        should be merged together. If ``None``, the default behavior is that the input directly
        maps to the output. See :class:`pipefunc.map.MapSpec` for details.
    **kwargs
        Additional keyword arguments passed to the base :class:`pipefunc.PipeFunc`.
    """

    if mapspec is None:
        mapspec = f"edges[d, e] -> {output_name}[i, j]"

    def decorator(f: Callable[..., Any]) -> GraphPipeFunc:
        @wraps(f)
        def wrapper(edges: list[tuple[Any, Any, dict]]) -> Any:
            # When mapped, receives single (uv, v, attrs) tuple:
            uv, v, attrs = edges
            return f(uv, v, attrs)

        return GraphPipeFunc(
            wrapper,
            output_name,
            level="edge",
            mapspec=mapspec,
            **kwargs,
        )

    return decorator
