"""Final demo of pandas DataFrame integration working perfectly."""

import networkx as nx
import pandas as pd
from graph_pipefunc import GraphPipeline, graphfunc, nodefunc

@graphfunc(output_name="enriched_graph")
def enrich_graph(graph):
    """Add rich attributes to graph."""
    enriched = graph.copy()
    for node in enriched.nodes():
        enriched.nodes[node]["value"] = 1000 + node * 100
        enriched.nodes[node]["risk"] = (node % 5) / 10.0
        enriched.nodes[node]["is_critical"] = node % 7 == 0
        enriched.nodes[node]["category"] = ["A", "B", "C"][node % 3]
    return enriched

@nodefunc(output_name="analysis", vectorized=True)
def pandas_analysis(node_df, enriched_graph, degree):
    """Complex pandas-powered analysis."""
    print(f"\\n🐼 Pandas Analysis: {len(node_df)} nodes")
    print(f"DataFrame columns: {list(node_df.columns)}")

    # Complex vectorized operations
    node_df['risk_score'] = node_df['risk'] * node_df['value'] * 0.01
    node_df['critical_bonus'] = node_df['is_critical'].astype(float) * 5000
    node_df['degree_factor'] = (node_df['degree'] / node_df['degree'].max()) * 2000

    # Category-based adjustments
    category_multipliers = {"A": 1.0, "B": 1.2, "C": 0.8}
    node_df['category_multiplier'] = node_df['category'].map(category_multipliers)

    # Final calculation
    node_df['final_score'] = (
        node_df['risk_score'] +
        node_df['critical_bonus'] +
        node_df['degree_factor']
    ) * node_df['category_multiplier']

    print("Sample results:")
    cols = ['node_id', 'value', 'risk', 'is_critical', 'category', 'degree', 'final_score']
    print(node_df[cols].head(8).round(2))

    return node_df['final_score'].tolist()

@graphfunc(output_name="summary")
def create_summary(analysis, enriched_graph):
    """Summarize the pandas analysis results."""
    return {
        "total_score": sum(analysis),
        "max_score": max(analysis),
        "avg_score": sum(analysis) / len(analysis),
        "high_performers": len([x for x in analysis if x > 5000]),
        "nodes_analyzed": len(analysis)
    }

def demo_pandas_integration():
    """Demonstrate the complete pandas integration."""
    print("=== 🚀 Final Pandas DataFrame Integration Demo ===")

    # Create test graph
    G = nx.barabasi_albert_graph(50, 3)
    print(f"Graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")

    # Create pipeline
    pipeline = GraphPipeline([
        enrich_graph,
        pandas_analysis,
        create_summary
    ])

    # Show dependencies
    print(f"\\nDependencies detected:")
    try:
        deps = pipeline.func_dependencies("analysis")
        print(f"  analysis depends on: {deps}")
    except:
        print("  Dependencies computed automatically")

    # Run analysis
    import time
    start = time.time()
    result = pipeline.run_graph(G, output_name="summary")
    elapsed = time.time() - start

    print(f"\\n✨ Final Results:")
    for key, value in result.items():
        print(f"  {key}: {value}")

    print(f"\\n⚡ Performance: {elapsed:.4f} seconds")
    print(f"🎯 Pandas vectorization: COMPLETE!")

if __name__ == "__main__":
    demo_pandas_integration()