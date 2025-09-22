"""
Production Infrastructure Analysis System

Simplified pipefunc + networkx integration for infrastructure failure cost.
"""

# %%
from typing import Any
import numpy as np

# from asyncio import graph  # Not needed
from graph_pipefunc import GraphPipeline, graphfunc, nodefunc
import networkx as nx
from loguru import logger


# %%


def _nodes_from_split_dict(
    nodes_data: dict[str, list[Any]],
) -> list[tuple[str, dict[str, Any]]]:
    """Convert split dict format (output of df.to_dict(orient='split')) to list of (node_id, attributes) tuples"""
    return [
        (
            nodes_data["index"][i],
            {
                nodes_data["columns"][col]: nodes_data["data"][i][col]
                for col in range(len(nodes_data["columns"]))
            },
        )
        for i in range(len(nodes_data["index"]))
    ]


def create_water_network():
    """Real water infrastructure network."""

    G: nx.DiGraph = nx.DiGraph()

    nodes_data: dict[str, list[Any]] = {
        "index": [
            # Water treatment plants
            "wtp_north",
            "wtp_south",
            # Pumping stations
            "ps_main",
            "ps_north",
            "ps_south",
            # Reservoirs
            "res_highland",
            "res_valley",
            "res_coastal",
        ],
        "columns": ["wtp_value", "failure_probability", "capacity_mgl", "type"],
        "data": [
            [10000, 0.9, 50, "treatment"],
            [30000, 0.8, 75, "treatment"],
            [15000, 1.0, 80, "pumping"],
            [8000, 1.0, 30, "pumping"],
            [10000, 1.0, 40, "pumping"],
            [5000, 0.7, 20, "storage"],
            [6000, 0.8, 25, "storage"],
            [4000, 0.9, 15, "storage"],
        ],
    }

    G.add_nodes_from(_nodes_from_split_dict(nodes_data))

    # Network topology
    edges = [
        ("wtp_north", "ps_main"),
        ("wtp_south", "ps_main"),
        ("ps_main", "ps_north"),
        ("ps_main", "ps_south"),
        ("ps_north", "res_highland"),
        ("ps_north", "res_valley"),
        ("ps_south", "res_coastal"),
    ]

    G.add_edges_from(edges)

    return G


def create_power_network():
    """Real power infrastructure network."""

    G: nx.DiGraph = nx.DiGraph()

    nodes_data: dict[str, list[Any]] = {
        "index": [
            # Primary Substations
            "sub_primary_a",
            "sub_primary_b",
            # Secondary Substations
            "sub_sec_01",
            "sub_sec_02",
            "sub_sec_03",
            "sub_sec_04",
        ],
        "columns": ["wtp_value", "failure_probability", "voltage_kv", "type"],
        "data": [
            [50000, 0.8, 132, "primary_substation"],
            [45000, 0.85, 132, "primary_substation"],
            [12000, 1.0, 33, "secondary_substation"],
            [10000, 1.0, 33, "secondary_substation"],
            [15000, 1.0, 33, "secondary_substation"],
            [8000, 0.7, 33, "secondary_substation"],
        ],
    }

    G.add_nodes_from(_nodes_from_split_dict(nodes_data))

    # Network topology
    edges = [
        ("sub_primary_a", "sub_sec_01"),
        ("sub_primary_a", "sub_sec_02"),
        ("sub_primary_b", "sub_sec_03"),
        ("sub_primary_b", "sub_sec_04"),
    ]

    G.add_edges_from(edges)

    return G


def create_combined_network():
    """Combined water and power infrastructure network."""

    G_water = create_water_network()
    G_power = create_power_network()

    # Combine graphs
    G_combined = nx.compose(G_water, G_power)

    # Add interdependencies (e.g., power to water)
    inter_edges = [
        ("sub_sec_01", "wtp_north"),
        ("sub_sec_01", "ps_main"),
        ("sub_sec_01", "ps_north"),
        ("sub_sec_03", "wtp_south"),
        ("sub_sec_03", "ps_south"),
        ("sub_sec_02", "res_highland"),
        ("sub_sec_02", "res_valley"),
        ("sub_sec_04", "res_coastal"),
    ]

    G_combined.add_edges_from(inter_edges)

    return G_combined


# %%


@nodefunc(output_name="cost_externality")
def compute_externality(
    is_failed: bool,
    wtp_value: float,
    failure_probability: float,
    failed_graph: nx.DiGraph,
) -> float:
    """Compute externality cost for a node based on its attributes."""
    # Note: failed_graph parameter is used for dependency detection but not in computation
    return failure_probability * ((1 if is_failed else 0) * wtp_value)


@nodefunc(output_name="cost_reliability")
def compute_reliability_cost(
    is_failed: bool, wtp_value: float, failed_graph: nx.DiGraph
) -> float:
    """Compute reliability cost for a node based on its attributes."""
    # Note: failed_graph parameter is used for dependency detection but not in computation
    if not is_failed:
        return 0.0
    return wtp_value * 0.5  # Example fixed cost for failed nodes


@graphfunc(output_name="direct_failure_graph")
def apply_explicit_failures(graph: nx.DiGraph, failure_scenario: dict) -> nx.DiGraph:
    """Apply explicit failures to the graph."""
    failed_graph = graph.copy()

    # Explicitly fail certain nodes for testing
    for node in failed_graph.nodes():
        if node in failure_scenario:
            failed_graph.nodes[node]["is_failed"] = failure_scenario[node]
        else:
            failed_graph.nodes[node]["is_failed"] = False

    logger.info("Applied explicit failures to treatment plants and primary substations")
    return failed_graph


@graphfunc(output_name="failed_graph")
def propagate_failures(direct_failure_graph: nx.DiGraph) -> nx.DiGraph:
    """Propagate failures through the network based on dependencies."""
    failed_graph = direct_failure_graph.copy()

    # Simple failure propagation logic:
    # If a node is failed, all downstream nodes also fail
    for node in nx.topological_sort(failed_graph):
        if failed_graph.nodes[node].get("is_failed", False):
            for successor in failed_graph.successors(node):
                failed_graph.nodes[successor]["is_failed"] = True

    logger.info("Propagated failures through the network")
    return failed_graph


@graphfunc(output_name="total_cost")
def compute_total_cost(
    cost_externality: list[float], cost_reliability: list[float]
) -> float:
    """Compute total cost from externality and reliability costs."""
    total_externality = sum(cost_externality)
    total_reliability = sum(cost_reliability)
    total_cost = total_externality + total_reliability

    logger.info(f"Computed total cost: {total_cost}")
    return total_cost


# %%

failure_scenario = {
    # Explicitly fail certain nodes for testing
    "wtp_north": True,
    "sub_primary_a": True,
}

G = create_combined_network()

# %%
# Create and run the infrastructure analysis pipeline

"""Run the complete infrastructure failure cost analysis."""

# Create pipeline with all the transformation steps
pipeline = GraphPipeline(
    [
        apply_explicit_failures,  # G + failure_scenario -> direct_failure_graph
        propagate_failures,  # direct_failure_graph -> failed_graph
        compute_externality,  # failed_graph (node attrs) -> cost_externality (list)
        compute_reliability_cost,  # failed_graph (node attrs) -> cost_reliability (list)
        compute_total_cost,  # cost_externality + cost_reliability -> total_cost
    ]
)

print("=== Infrastructure Failure Cost Analysis ===")
print(f"Network: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
print(f"Initial failures: {list(failure_scenario.keys())}")

# Show pipeline dependencies
print("\nPipeline dependencies:")
for func_name in [
    "direct_failure_graph",
    "failed_graph",
    "cost_externality",
    "cost_reliability",
    "total_cost",
]:
    try:
        deps = pipeline.func_dependencies(func_name)
        print(f"  {func_name} depends on: {deps}")
    except Exception:
        print(f"  {func_name}: dependencies computed automatically")

# Run the complete analysis
print("\n=== Running Analysis ===")

# Pass the failure_scenario as a parameter
total_cost = pipeline.run_graph(
    G, output_name="total_cost", failure_scenario=failure_scenario
)

print(f"\nTotal infrastructure failure cost: ${total_cost:,.2f}")

# Get intermediate results for detailed analysis
print("\n=== Detailed Results ===")

failed_graph = pipeline.run_graph(
    G, output_name="failed_graph", failure_scenario=failure_scenario
)
cost_externality = pipeline.run_graph(
    G, output_name="cost_externality", failure_scenario=failure_scenario
)
cost_reliability = pipeline.run_graph(
    G, output_name="cost_reliability", failure_scenario=failure_scenario
)

print("Node-level analysis:")
for i, node in enumerate(failed_graph.nodes()):
    attrs = failed_graph.nodes[node]
    is_failed = attrs.get("is_failed", False)
    ext_cost = cost_externality[i]
    rel_cost = cost_reliability[i]
    total_node_cost = ext_cost + rel_cost

    status = "FAILED" if is_failed else "operational"
    print(
        f"  {node:20} [{status:10}]: ${total_node_cost:8.2f} (ext: ${ext_cost:6.2f}, rel: ${rel_cost:6.2f})"
    )
