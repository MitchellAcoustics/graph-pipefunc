"""Test the new simplified API design."""

import networkx as nx
from graph_pipefunc import GraphPipeline, graphfunc, nodefunc

# Example of what we want to achieve:

@graphfunc(output_name="density")
def compute_density(graph):
    """Standard graph operation."""
    return nx.density(graph)

@nodefunc(output_name="cost")
def compute_cost(wtp_value, is_failed, density):
    """
    Simplified node operation - parameters directly map to:
    - wtp_value: node attribute
    - is_failed: node attribute
    - density: result from graph operation
    """
    return wtp_value * is_failed * density

# Test with a simple graph
if __name__ == "__main__":
    G = nx.karate_club_graph()

    # Add node attributes
    for node in G.nodes():
        G.nodes[node]["wtp_value"] = 10.0 + node
        G.nodes[node]["is_failed"] = 1 if node % 3 == 0 else 0

    pipeline = GraphPipeline([compute_density, compute_cost])

    print("Testing simplified API...")
    try:
        costs = pipeline.run_graph(G, output_name="cost")
        print(f"Success! Computed costs: {costs[:5]}")
    except Exception as e:
        print(f"Current implementation error: {e}")
        print("Need to implement simplified signature support")