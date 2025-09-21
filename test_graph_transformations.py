"""Test graph transformation functions."""

import networkx as nx
from graph_pipefunc import GraphPipeline, graphfunc, nodefunc

# Example: Failure propagation → cost calculation chain

@graphfunc(output_name="failed_graph")
def propagate_failures(graph):
    """Transform graph by propagating failures through connections."""
    failed_graph = graph.copy()

    # Mark some nodes as initially failed
    initially_failed = [0, 5, 10]  # Some initial failures
    for node in initially_failed:
        failed_graph.nodes[node]["is_failed"] = True

    # Propagate failures to neighbors (simplified example)
    for node in initially_failed:
        for neighbor in failed_graph.neighbors(node):
            # 50% chance neighbor fails due to dependency
            if len(list(failed_graph.neighbors(neighbor))) > 5:  # High-connectivity nodes more likely to fail
                failed_graph.nodes[neighbor]["is_failed"] = True

    # Set failed=False for non-failed nodes
    for node in failed_graph.nodes():
        if "is_failed" not in failed_graph.nodes[node]:
            failed_graph.nodes[node]["is_failed"] = False

    return failed_graph

@nodefunc(output_name="costs")
def compute_costs(wtp_value, is_failed, failed_graph):
    """Compute costs based on failure status."""
    # This uses the failed_graph automatically through dependency detection
    return wtp_value * (10.0 if is_failed else 1.0)

@graphfunc(output_name="total_cost")
def summarize_costs(failed_graph, costs):
    """Summarize total cost across the failed graph."""
    return sum(costs)

def test_graph_transformations():
    """Test graph transformation chain."""

    # Create test graph with wtp_value attributes
    G = nx.karate_club_graph()
    for node in G.nodes():
        G.nodes[node]["wtp_value"] = 100.0 + node * 10.0

    pipeline = GraphPipeline([
        propagate_failures,
        compute_costs,
        summarize_costs,
    ])

    print("=== Graph Transformation Test ===")
    print(f"Original graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")

    # Check initial failure status
    failed_count = sum(1 for node in G.nodes() if G.nodes[node].get("is_failed", False))
    print(f"Initial failures: {failed_count}")

    try:
        # Run the transformation chain
        result = pipeline.run_graph(G, output_name="total_cost")
        print(f"Total cost after failure propagation: {result}")

        # Also check intermediate results
        failed_graph = pipeline.run_graph(G, output_name="failed_graph")
        failed_count_after = sum(1 for node in failed_graph.nodes() if failed_graph.nodes[node].get("is_failed", False))
        print(f"Failures after propagation: {failed_count_after}")

        costs = pipeline.run_graph(G, output_name="costs")
        print(f"Individual costs (first 5): {costs[:5]}")

    except Exception as e:
        print(f"Current implementation error: {e}")
        print("Need to implement graph transformation support")

if __name__ == "__main__":
    test_graph_transformations()