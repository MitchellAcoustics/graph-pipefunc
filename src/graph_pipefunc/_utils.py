"""Utility functions for graph operations."""

import networkx as nx
from typing import Any


def combine_node_results(
    graph: nx.Graph,
    node_results: list[Any],
    attribute_name: str,
) -> nx.Graph:
    """Combine per-node results back into graph.

    Parameters
    ----------
    graph
        Original graph.
    node_results
        Results from node operations.
    attribute_name
        Node attribute name to store results.

    Returns
    -------
    Graph with results as node attributes.
    """
    result_graph = graph.copy()
    for node, result in zip(graph.nodes(), node_results):
        result_graph.nodes[node][attribute_name] = result
    return result_graph


def combine_edge_results(
    graph: nx.Graph,
    edge_results: list[Any],
    attribute_name: str,
) -> nx.Graph:
    """Combine per-edge results back into graph.

    Parameters
    ----------
    graph
        Original graph.
    edge_results
        Results from edge operations.
    attribute_name
        Edge attribute name to store results.

    Returns
    -------
    Graph with results as edge attributes.
    """
    result_graph = graph.copy()
    for edge, result in zip(graph.edges(), edge_results):
        result_graph.edges[edge][attribute_name] = result
    return result_graph
