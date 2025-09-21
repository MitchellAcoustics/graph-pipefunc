"""Test pandas DataFrame integration for vectorized node operations."""

import networkx as nx
import pandas as pd
from graph_pipefunc import GraphPipeline, graphfunc, nodefunc

# Example: Vectorized cost calculation using pandas

@nodefunc(output_name="costs_vectorized", vectorized=True)
def compute_costs_vectorized(node_df):
    """Compute costs using pandas DataFrame for vectorization."""
    # node_df is a DataFrame with columns: node_id, wtp_value, is_failed, etc.
    print(f"Received DataFrame with shape: {node_df.shape}")
    print(f"Columns: {list(node_df.columns)}")
    print(f"First few rows:\n{node_df.head()}")

    # Vectorized computation using pandas
    node_df['cost'] = node_df['wtp_value'] * (10.0 * node_df['is_failed'] + 1.0 * (~node_df['is_failed']))

    # Return the cost column as a list for compatibility with current system
    return node_df['cost'].tolist()

@nodefunc(output_name="costs_traditional")
def compute_costs_traditional(wtp_value, is_failed):
    """Traditional per-node computation for comparison."""
    return wtp_value * (10.0 if is_failed else 1.0)

def test_pandas_integration():
    """Test pandas DataFrame integration."""

    # Create test graph with attributes
    G = nx.karate_club_graph()
    for node in G.nodes():
        G.nodes[node]["wtp_value"] = 100.0 + node * 10.0
        G.nodes[node]["is_failed"] = node % 5 == 0  # Every 5th node fails

    print("=== Pandas DataFrame Integration Test ===")

    # Test traditional approach first
    pipeline_traditional = GraphPipeline([compute_costs_traditional])

    print("\\n=== Traditional Approach ===")
    costs_traditional = pipeline_traditional.run_graph(G, output_name="costs_traditional")
    print(f"Traditional costs (first 5): {costs_traditional[:5]}")

    # Test pandas approach (once implemented)
    try:
        pipeline_vectorized = GraphPipeline([compute_costs_vectorized])

        print("\\n=== Pandas Vectorized Approach ===")
        costs_vectorized = pipeline_vectorized.run_graph(G, output_name="costs_vectorized")
        print(f"Vectorized costs (first 5): {costs_vectorized[:5]}")

        # Compare results
        print(f"\\nResults match: {costs_traditional == costs_vectorized}")

    except Exception as e:
        print(f"\\nVectorized approach error: {e}")
        print("Need to implement pandas DataFrame integration")

if __name__ == "__main__":
    test_pandas_integration()