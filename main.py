"""E1ntry point for the DFS visual learning environment.

Run with:  python main.py           # just step through a DFS
           python main.py F         # search for node 'F' and highlight when found
"""

import sys

from graph import sample_graph
from visualizer import DFSVisualizer


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else None
    g = sample_graph()
    viz = DFSVisualizer(g, target=target)
    viz.run()


if __name__ == "__main__":
    main()
