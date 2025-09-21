"""Test complex pandas DataFrame operations with graph transformations."""

import networkx as nx
import pandas as pd
from graph_pipefunc import GraphPipeline, graphfunc, nodefunc

@graphfunc(output_name="failed_graph")
def propagate_failures(graph):
    """Create a graph with failure attributes."""
    failed_graph = graph.copy()

    # Add complex attributes
    for node in failed_graph.nodes():
        failed_graph.nodes[node]["risk_score"] = (node % 7) / 10.0  # 0.0 to 0.6
        failed_graph.nodes[node]["base_cost"] = 1000 + node * 50
        failed_graph.nodes[node]["is_critical"] = node % 8 == 0  # Every 8th node
        failed_graph.nodes[node]["is_failed"] = (node % 10 == 0) or (node % 13 == 0)  # Complex failure pattern

    return failed_graph

@nodefunc(output_name="risk_adjusted_costs", vectorized=True)
def compute_risk_costs(node_df, failed_graph):
    """Complex vectorized risk calculation using pandas."""
    print(f"\\nVectorized computation on {len(node_df)} nodes")
    print(f"Columns: {list(node_df.columns)}")

    # Complex pandas vectorized operations
    node_df['failure_multiplier'] = node_df['is_failed'].astype(float) * 5.0 + 1.0
    node_df['critical_bonus'] = node_df['is_critical'].astype(float) * 2000
    node_df['risk_penalty'] = node_df['risk_score'] * node_df['base_cost'] * 0.5
    node_df['degree_factor'] = (node_df['degree'] / node_df['degree'].max()) * 1000

    # Final complex calculation
    node_df['total_cost'] = (
        node_df['base_cost'] * node_df['failure_multiplier'] +
        node_df['critical_bonus'] +
        node_df['risk_penalty'] +
        node_df['degree_factor']
    )

    print(f"Sample calculations (first 5):")
    display_cols = ['node_id', 'base_cost', 'is_failed', 'is_critical', 'risk_score', 'degree', 'total_cost']
    print(node_df[display_cols].head().to_string(index=False))

    return node_df['total_cost'].tolist()

@nodefunc(output_name="risk_adjusted_costs_traditional")
def compute_risk_costs_traditional(base_cost, is_failed, is_critical, risk_score, degree, failed_graph):
    """Traditional per-node computation for comparison."""
    max_degree = max(dict(failed_graph.degree()).values())  # Need max degree for normalization

    failure_multiplier = (5.0 if is_failed else 1.0)
    critical_bonus = (2000 if is_critical else 0)
    risk_penalty = risk_score * base_cost * 0.5
    degree_factor = (degree / max_degree) * 1000

    total_cost = (
        base_cost * failure_multiplier +
        critical_bonus +
        risk_penalty +
        degree_factor
    )

    return total_cost

@graphfunc(output_name="cost_summary")
def summarize_costs(risk_adjusted_costs, failed_graph):
    """Summarize costs with statistics."""
    total_cost = sum(risk_adjusted_costs)
    failed_nodes = sum(1 for node in failed_graph.nodes() if failed_graph.nodes[node]['is_failed'])
    critical_nodes = sum(1 for node in failed_graph.nodes() if failed_graph.nodes[node]['is_critical'])

    return {
        "total_cost": total_cost,
        "avg_cost": total_cost / len(risk_adjusted_costs),
        "max_cost": max(risk_adjusted_costs),
        "failed_nodes": failed_nodes,
        "critical_nodes": critical_nodes,
        "nodes_processed": len(risk_adjusted_costs)
    }

def test_complex_pandas():
    """Test complex pandas operations with graph transformations."""

    # Create larger test graph for better performance comparison
    G = nx.barabasi_albert_graph(100, 3)  # Scale-free network with 100 nodes

    print("=== Complex Pandas Integration Test ===")
    print(f"Graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")

    # Test vectorized approach
    pipeline_vectorized = GraphPipeline([
        propagate_failures,
        compute_risk_costs,
        summarize_costs
    ])

    print("\\n=== Vectorized Approach ===")
    import time
    start_time = time.time()
    summary = pipeline_vectorized.run_graph(G, output_name="cost_summary")
    vectorized_time = time.time() - start_time

    print(f"\\nCost Summary: {summary}")
    print(f"Vectorized computation time: {vectorized_time:.4f} seconds")

    # Test traditional approach
    pipeline_traditional = GraphPipeline([
        propagate_failures,
        compute_risk_costs_traditional,
        summarize_costs
    ])

    print("\\n=== Traditional Approach ===")
    start_time = time.time()
    summary_traditional = pipeline_traditional.run_graph(G, output_name="cost_summary")
    traditional_time = time.time() - start_time

    print(f"Traditional computation time: {traditional_time:.4f} seconds")
    print(f"Speedup: {traditional_time / vectorized_time:.2f}x faster with pandas")

    # Compare results
    costs_vectorized = pipeline_vectorized.run_graph(G, output_name="risk_adjusted_costs")
    costs_traditional = pipeline_traditional.run_graph(G, output_name="risk_adjusted_costs_traditional")

    print(f"\\nResults comparison:")
    print(f"Results match: {abs(sum(costs_vectorized) - sum(costs_traditional)) < 0.01}")
    print(f"Vectorized total: {sum(costs_vectorized):.2f}")
    print(f"Traditional total: {sum(costs_traditional):.2f}")

if __name__ == "__main__":
    test_complex_pandas()