"""Debug graph transformation behavior."""

import networkx as nx
from graph_pipefunc import GraphPipeline, graphfunc, nodefunc

@graphfunc(output_name="failed_graph")
def propagate_failures(graph):
    """Transform graph by propagating failures."""
    failed_graph = graph.copy()

    # Mark node 0 as failed for testing
    failed_graph.nodes[0]["is_failed"] = True
    failed_graph.nodes[0]["wtp_value"] = 999.0  # Change value to detect which graph is used

    for node in failed_graph.nodes():
        if "is_failed" not in failed_graph.nodes[node]:
            failed_graph.nodes[node]["is_failed"] = False

    print(f"propagate_failures: marked node 0 as failed with wtp_value=999")
    return failed_graph

@nodefunc(output_name="costs")
def compute_costs(wtp_value, is_failed, failed_graph):
    """Compute costs - debug which graph is used."""
    print(f"compute_costs called: wtp_value={wtp_value}, is_failed={is_failed}, graph_nodes={failed_graph.number_of_nodes() if failed_graph else 'None'}")
    cost = wtp_value * (10.0 if is_failed else 1.0)
    return cost

# Test
G = nx.karate_club_graph()
for node in G.nodes():
    G.nodes[node]["wtp_value"] = 100.0 + node

pipeline = GraphPipeline([propagate_failures, compute_costs])

print("=== Debug Graph Transformation ===")
print("Pipeline dependencies:")
try:
    deps = pipeline.func_dependencies("costs")
    print(f"  costs depends on: {deps}")
except:
    print("  Could not get dependencies")

print("Original graph node 0:", dict(G.nodes[0]))

costs = pipeline.run_graph(G, output_name="costs")
print(f"Cost for node 0: {costs[0]}")

failed_graph = pipeline.run_graph(G, output_name="failed_graph")
print("Failed graph node 0:", dict(failed_graph.nodes[0]))