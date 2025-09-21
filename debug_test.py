"""Debug test to understand parameter resolution."""

import networkx as nx
from graph_pipefunc import GraphPipeline, graphfunc, nodefunc


@graphfunc(output_name="density")
def compute_density(graph):
    """Compute graph density."""
    # print(f"compute_density called with graph: {type(graph)}")
    return nx.density(graph)


@nodefunc(output_name="raw_centrality")
def compute_raw_centrality(node_id, attrs, neighbors, density):
    """Compute raw centrality using automatic graph context and dependency."""
    # print(f"compute_raw_centrality called for node {node_id} with {len(neighbors)} neighbors, density: {density}")
    return len(neighbors) * density * attrs.get("weight", 1.0)


def test_simple_dependency():
    """Test simple graph->node dependency."""

    # Create test graph
    G = nx.karate_club_graph()

    # Add some attributes
    for node in G.nodes():
        G.nodes[node]["weight"] = 1.0

    # Create pipeline
    pipeline = GraphPipeline([compute_density, compute_raw_centrality])

    print("=== Simple Dependency Test ===")
    print(f"Pipeline functions: {[f.output_name for f in pipeline.functions]}")

    # Test individual functions
    print("\n=== Testing Individual Functions ===")

    # Test density first
    density = pipeline.run_graph(G, output_name="density")
    print(f"Density result: {density}")

    # Test node operation
    raw_centrality = pipeline.run_graph(G, output_name="raw_centrality")
    print(f"Raw centrality results (first 5): {raw_centrality[:5]}")


if __name__ == "__main__":
    test_simple_dependency()