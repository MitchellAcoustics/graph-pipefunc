"""Debug neighbors context."""

import networkx as nx
from graph_pipefunc import GraphPipeline, graphfunc, nodefunc


@graphfunc(output_name="density")
def compute_density(graph):
    return nx.density(graph)


@nodefunc(output_name="debug_neighbors")
def debug_neighbors_func(node_id, neighbors, density):
    print(f"Node {node_id}: neighbors={neighbors}, len={len(neighbors)}")
    return len(neighbors)


# Test
G = nx.karate_club_graph()
print(f"Graph has {G.number_of_nodes()} nodes and {G.number_of_edges()} edges")
print("Sample neighbors directly from graph:")
for i in range(3):
    neighbors = list(G.neighbors(i))
    print(f"  Node {i}: {len(neighbors)} neighbors = {neighbors}")

pipeline = GraphPipeline([compute_density, debug_neighbors_func])
print("\nTesting through pipeline:")
result = pipeline.run_graph(G, output_name="debug_neighbors")
print(f"Results: {result[:5]}")