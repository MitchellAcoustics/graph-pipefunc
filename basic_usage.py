"""
Advanced usage of graph-pipefunc demonstrating multi-step pipelines with dependencies.

This example showcases:
- Graph-level functions (@graphfunc)
- Node-level functions with automatic attribute and graph context resolution (@nodefunc)
- Edge-level functions with cross-level dependencies (@edgefunc)
- Automatic dependency detection and resolution
- Pipeline introspection and modification
- Partial pipeline execution

Key features demonstrated:
1. Simple, declarative function signatures (no manual dependency specification)
2. Automatic parameter resolution from node attributes and graph context
3. Cross-level dependencies (edge functions using node-level results)
4. Complex pipeline orchestration with automatic topological sorting
"""

# %%
from typing import Any
import networkx as nx
from graph_pipefunc import (
    GraphPipeline,
    graphfunc,
    nodefunc,
    edgefunc,
)


# %%
# Step 1: Basic graph analysis
@graphfunc(output_name="density")
def compute_density(graph: nx.Graph) -> float:
    """Compute graph density."""
    return nx.density(graph)


@graphfunc(output_name="num_nodes")
def count_nodes(graph: nx.Graph) -> int:
    """Count number of nodes."""
    return graph.number_of_nodes()


# %%
# Step 2: Node-level analysis using simplified API
@nodefunc(output_name="raw_centrality")
def compute_raw_centrality(weight: float, importance: float, degree: int) -> float:
    """Calculate raw centrality using node attributes and graph context."""
    return weight * importance * (degree + 1)  # +1 to avoid zero


@graphfunc(output_name="normalized_centrality")
def normalize_centrality(raw_centrality: list[float], num_nodes: int) -> list[float]:
    """Normalize centrality by graph size - demonstrates dependency between functions."""
    max_centrality = max(raw_centrality) if raw_centrality else 1.0
    normalization_factor = max_centrality * num_nodes
    return [c / normalization_factor for c in raw_centrality]


# %%
# Step 3: Edge analysis with cross-level dependencies
@edgefunc(output_name="raw_edge_weights")
def compute_edge_weights(u: Any, v: Any, attrs: dict, u_raw_centrality: float, v_raw_centrality: float) -> float:
    """Compute edge weights considering endpoint centralities."""
    base_weight = attrs.get("weight", 1.0)
    centrality_boost = (u_raw_centrality + v_raw_centrality) * 0.1
    return base_weight * (1.0 + centrality_boost)


@graphfunc(output_name="edge_statistics")
def analyze_edges(raw_edge_weights: list[float], density: float) -> dict:
    """Analyze edge weights considering graph density - multiple dependencies."""
    if not raw_edge_weights:
        return {"mean": 0, "std": 0, "density_factor": density}

    import statistics

    return {
        "mean": statistics.mean(raw_edge_weights),
        "std": statistics.stdev(raw_edge_weights) if len(raw_edge_weights) > 1 else 0,
        "density_factor": density,
        "count": len(raw_edge_weights),
    }


# %%
# Step 4: Node analysis with neighbors context
@nodefunc(output_name="node_influence")
def compute_node_influence(weight: float, neighbors: list, raw_centrality: float) -> float:
    """Compute node influence using neighbors and centrality."""
    neighbor_count = len(neighbors)
    return weight * raw_centrality * (1.0 + neighbor_count * 0.1)


# %%
# Step 5: Final analysis combining all previous results
@graphfunc(output_name="network_summary")
def summarize_network(
    density: float,
    num_nodes: int,
    normalized_centrality: list[float],
    edge_statistics: dict,
    node_influence: list[float],
) -> dict:
    """Create comprehensive network summary - depends on all previous steps."""
    return {
        "basic_stats": {
            "density": density,
            "num_nodes": num_nodes,
            "num_edges": edge_statistics["count"],
        },
        "centrality_stats": {
            "max_centrality": max(normalized_centrality)
            if normalized_centrality
            else 0,
            "mean_centrality": sum(normalized_centrality) / len(normalized_centrality)
            if normalized_centrality
            else 0,
        },
        "influence_stats": {
            "max_influence": max(node_influence) if node_influence else 0,
            "total_influence": sum(node_influence) if node_influence else 0,
        },
        "edge_stats": edge_statistics,
        "network_type": "dense" if density > 0.1 else "sparse",
    }


# %%
# Create pipeline with all functions
pipeline = GraphPipeline(
    [
        compute_density,
        count_nodes,
        compute_raw_centrality,
        normalize_centrality,
        compute_edge_weights,
        analyze_edges,
        compute_node_influence,
        summarize_network,
    ]
)

print("Pipeline created with", len(pipeline._pipeline.functions), "functions")
print("Functions:", [f.output_name for f in pipeline._pipeline.functions])

# %%
# Demonstrate Pipeline functionality
print("\n=== Pipeline Analysis ===")
print("Pipeline dependency graph has", pipeline.graph.number_of_nodes(), "nodes")
print("All output names:", sorted(pipeline.all_output_names))

# Show function dependencies
print("\nFunction dependencies:")
for func_name in ["normalized_centrality", "edge_statistics", "network_summary"]:
    deps = pipeline.func_dependencies(func_name)
    print(f"  {func_name} depends on: {deps}")

# %%
# Create sample graph with proper attributes
G = nx.karate_club_graph()
for node in G.nodes():
    G.nodes[node]["importance"] = 1.0 + node * 0.1  # Vary importance
    G.nodes[node]["weight"] = float(max(1, node))  # Ensure non-zero weights

# Add some edge weights
for u, v in G.edges():
    G.edges[u, v]["weight"] = 1.0 + (u + v) * 0.1

print("\n=== Sample Graph ===")
print(f"Karate club graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
print(f"Sample node attributes: {dict(list(G.nodes(data=True))[:3])}")
# Edge data comes as (u, v, attrs) tuples, need to format differently
sample_edges = [(u, v, attrs) for u, v, attrs in list(G.edges(data=True))[:3]]
print(f"Sample edges with attributes: {sample_edges}")

# %%
# Run the complete pipeline
print("\n=== Running Pipeline ===")
summary = pipeline.run_graph(G, output_name="network_summary")

print("Network Summary:")
for category, stats in summary.items():
    print(f"  {category}: {stats}")

# %%
# Demonstrate running partial pipeline
print("\n=== Partial Pipeline Execution ===")
basic_stats = pipeline.run_graph(
    G, output_name=["density", "num_nodes", "normalized_centrality"]
)
density, num_nodes, centrality = basic_stats

print(f"Basic stats: density={density:.3f}, nodes={num_nodes}")
print(f"Top 5 centralities: {centrality[:5]}")

# %%
# Demonstrate pipeline modification
print("\n=== Pipeline Modification ===")


# Add a new function dynamically
@graphfunc(output_name="clustering_coefficient")
def compute_clustering(graph: nx.Graph) -> float:
    """Compute average clustering coefficient."""
    return nx.average_clustering(graph)


print("Before adding function:", len(pipeline._pipeline.functions), "functions")
pipeline.add(compute_clustering)
print("After adding function:", len(pipeline._pipeline.functions), "functions")

# Run with the new function
clustering = pipeline.run_graph(G, output_name="clustering_coefficient")
print(f"Clustering coefficient: {clustering:.3f}")

# %%
# Demonstrate pipeline copying
print("\n=== Pipeline Copying ===")
copied_pipeline = pipeline.copy()
print("Copied pipeline type:", type(copied_pipeline))
print("Copied pipeline has run_graph:", hasattr(copied_pipeline, "run_graph"))

# Verify copy works
result = copied_pipeline.run_graph(G, output_name="density")
print(f"Result from copied pipeline: {result:.3f}")

# %%
