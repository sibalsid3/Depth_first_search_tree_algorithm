"""Directed graph data structure used by the DFS visualizer."""

from dataclasses import dataclass, field


@dataclass
class Graph:
    # adjacency[u] is an ordered list of neighbors of u (order controls DFS traversal order)
    adjacency: dict = field(default_factory=dict)
    # positions[u] = (x, y) in canvas coordinates
    positions: dict = field(default_factory=dict)

    def add_node(self, u, x, y):
        self.adjacency.setdefault(u, [])
        self.positions[u] = (x, y)

    def add_edge(self, u, v):
        self.adjacency.setdefault(u, []).append(v)
        self.adjacency.setdefault(v, self.adjacency.get(v, []))

    def vertices(self):
        return list(self.adjacency.keys())

    def neighbors(self, u):
        return list(self.adjacency.get(u, []))

    def edges(self):
        for u, nbrs in self.adjacency.items():
            for v in nbrs:
                yield (u, v)


def sample_graph():
    """A small directed graph that exhibits tree, back, forward, and cross edges."""
    g = Graph()
    # two weakly-connected components so a cross edge can occur
    # component 1: A,B,C,D,E,F
    g.add_node("A", 150, 120)
    g.add_node("B", 300, 80)
    g.add_node("C", 450, 120)
    g.add_node("D", 300, 220)
    g.add_node("E", 500, 260)
    g.add_node("F", 200, 320)
    # component 2: G,H
    g.add_node("G", 650, 150)
    g.add_node("H", 700, 300)

    # Edges chosen to produce each edge type during DFS starting from A
    g.add_edge("A", "B")   # tree
    g.add_edge("A", "D")   # forward (D becomes descendant via B->D)
    g.add_edge("A", "G")   # tree — G is now a child of A in the DFS tree
    g.add_edge("B", "D")   # tree
    g.add_edge("D", "E")   # tree
    g.add_edge("E", "C")   # tree
    g.add_edge("C", "A")   # back (A is ancestor of C)
    g.add_edge("F", "D")   # cross (D already finished when F is explored)
    g.add_edge("F", "E")   # cross
    g.add_edge("G", "H")   # tree
    g.add_edge("H", "G")   # back

    return g
