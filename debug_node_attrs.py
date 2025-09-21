"""Debug node attributes in karate club graph."""

import networkx as nx

G = nx.karate_club_graph()

# Check what attributes exist
print("First 5 nodes with attributes:")
for node in list(G.nodes(data=True))[:5]:
    print(f"  Node {node[0]}: {node[1]}")

# Add weight attributes like in debug_test.py
for node in G.nodes():
    G.nodes[node]["weight"] = 1.0

print("\nAfter adding weight=1.0:")
for node in list(G.nodes(data=True))[:3]:
    print(f"  Node {node[0]}: {node[1]}")