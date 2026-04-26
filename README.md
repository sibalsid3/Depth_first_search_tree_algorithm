# Topological Graph — DFS Visualizer

An interactive desktop application that visualizes Depth-First Search (DFS) on a directed graph, step by step. Nodes light up as they are discovered and finished, edges are color-coded by their DFS classification (tree, back, forward, cross), and discovered/finished timestamps are displayed live so you can watch the algorithm execute against the textbook pseudocode.

The project is also usable as a search demo: pass a target node on the command line and playback halts the moment that node is discovered.

---

## Screenshot of behavior

- **White** node — unvisited
- **Yellow** node — discovered, currently on the recursion stack
- **Blue** node — finished (recursion has returned)
- **Red ring** — node currently being explored
- **White edge** — tree edge (also thickens momentarily when traversed)
- **Red edge** — back edge
- **Blue edge** — forward edge
- **Green edge** — cross edge

Each node label shows `name` and, once timestamps exist, `discovered/finished`.

---

## Project structure

```
Topological_Graph/
├── main.py          # entry point — wires the graph and the visualizer
├── graph.py         # Graph data structure + the sample graph used in the demo
├── dfs.py           # Pure DFS algorithm exposed as an event generator
├── visualizer.py    # Tkinter UI that consumes DFS events and draws the canvas
├── requirements.txt # Python dependencies (pure standard library)
├── .gitignore       # Files git should ignore
└── README.md        # This file
```

---

## Modules in detail

### `main.py` — entry point

The thinnest possible launcher. It:

1. Reads an optional first command-line argument and treats it as a search target (`None` if absent).
2. Builds the demo graph by calling `sample_graph()`.
3. Constructs a `DFSVisualizer` over that graph and calls `.run()` to enter the Tkinter main loop.

You typically do not modify `main.py` — instead you change the graph in `graph.py` or the rendering in `visualizer.py`.

### `graph.py` — the graph data structure

Defines the `Graph` dataclass and the `sample_graph()` factory.

- `Graph.adjacency` — `dict[node, list[node]]`. The list is ordered, and **the order controls the order in which DFS visits neighbors**. This is important because it determines which edges become tree, back, forward, or cross edges.
- `Graph.positions` — `dict[node, (x, y)]`. Pixel coordinates on the visualizer canvas. The visualizer draws each node at its stored position; there is no automatic layout engine.
- `add_node(u, x, y)` — registers a node with a canvas position. Idempotent for the adjacency entry.
- `add_edge(u, v)` — adds a directed edge `u → v`. Also ensures `v` exists in the adjacency dict so it appears as a vertex even if it has no outgoing edges.
- `vertices()` / `neighbors(u)` / `edges()` — accessors used by the DFS module and the visualizer.
- `sample_graph()` — builds the demo: two weakly-connected components (`A–F` and `G–H`) deliberately wired so the DFS produces every edge type (tree, back, forward, cross). This is the graph that `main.py` passes to the visualizer.

To use a different graph, write your own factory (or modify `sample_graph()`) and pass the resulting `Graph` to `DFSVisualizer`.

### `dfs.py` — the DFS algorithm

Pure algorithm code with **no UI dependency**. Exposes:

- `dfs_events(graph)` — a generator that runs DFS on `graph` and yields a stream of typed event dictionaries. The visualizer iterates this stream to drive the animation, but you can also consume it from a script or a test.

Event types (string constants exported from the module):

| Constant         | Event `type`     | Payload (additional keys)                               |
|------------------|------------------|---------------------------------------------------------|
| `VISIT`          | `"visit"`        | `node`, `time`, `discovered`, `finished` (snapshots)    |
| `EDGE`           | `"edge"`         | `u`, `v`, `kind` (one of `tree`/`back`/`forward`/`cross`)|
| `END_RECURSION`  | `"end_recursion"`| `node`                                                  |
| `FINISH`         | `"finish"`       | `node`, `parent`, `time`, `discovered`, `finished`      |

Edge classification follows the standard DFS rules using discovery/finish timestamps:

- Neighbor not yet discovered → **tree edge** (and DFS recurses into it).
- Neighbor discovered but not finished → **back edge** (target is an ancestor on the stack).
- Neighbor finished and discovered *after* the source → **forward edge** (target is a descendant in another branch).
- Neighbor finished and discovered *before* the source → **cross edge** (target lives in a sibling/finished subtree).

Because the algorithm is a generator, the visualizer can step through it one event at a time without reimplementing DFS or coupling logic to rendering.

### `visualizer.py` — the Tkinter UI

Owns the window, canvas, controls, and all rendering. It consumes the event stream from `dfs.dfs_events` and updates internal state (`node_state`, `edge_state`, `discovered`, `finished`, `active_node`, `active_edge`) before redrawing.

Key class: `DFSVisualizer(graph, target=None)`

- `target` — optional node name. When the visualizer applies a `VISIT` event for that node, it sets `self.found = True` and stops `Run to End`.
- `step()` — apply the next single event and redraw. Wired to the **Next Step** button.
- `run_to_end()` — apply remaining events back-to-back. Stops early if the search target is found.
- `reset()` — clear all per-event state and rewind the event index to 0. The precomputed events list is reused, so a reset replays the same DFS deterministically.
- `run()` — enters `Tk.mainloop()`. Called by `main.py`.

Layout inside the window:

1. A canvas displaying the graph.
2. **Next Step** / **Run to End** / **Reset** buttons.
3. A status line printing the current event in human-readable form (e.g. `EDGE (A -> B) classified as TREE`).
4. Live `discovered[]` and `finished[]` tables.
5. A color legend.

The DFS events list is computed once in `__init__` and stored, which is why **Reset** does not re-run the algorithm — it just resets the index and the per-step state. Snapshot dicts inside events are defensively copied when applied, so resetting cannot corrupt later replays.

---

## Installation

### Prerequisites

- **Python 3.10 or newer** (the project uses `dataclasses` with default factories — older Pythons may also work, but 3.10+ is recommended).
- **Tkinter** must be available with your Python install. Tkinter ships with the standard CPython installer on Windows and macOS. On many Linux distributions you need to install it separately, e.g.:
  ```bash
  sudo apt install python3-tk        # Debian / Ubuntu
  sudo dnf install python3-tkinter   # Fedora
  ```

### Get the code

```bash
git clone <your-repo-url> Topological_Graph
cd Topological_Graph
```

### Create a virtual environment (recommended)

**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**Windows (cmd.exe):**
```cmd
python -m venv .venv
.venv\Scripts\activate.bat
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

The project itself uses only the Python standard library, so this command will not install third-party packages today. The file is provided so future dependencies can be added in the conventional way.

---

## Running the program

From the project root, with the virtual environment active:

```bash
# Step through a DFS of the built-in sample graph
python main.py

# Step through a DFS that stops the moment node F is discovered
python main.py F
```

Inside the window:

- Click **Next Step** to advance the DFS by one event.
- Click **Run to End** to finish the traversal in one go (or stop at the search target if one was supplied).
- Click **Reset** to clear state and replay from the beginning.

---

## Customizing the graph

Edit `sample_graph()` in `graph.py`, or write your own factory:

```python
from graph import Graph
from visualizer import DFSVisualizer

g = Graph()
g.add_node("X", 100, 100)
g.add_node("Y", 300, 100)
g.add_edge("X", "Y")

DFSVisualizer(g).run()
```

Remember:

- Positions are in canvas pixels (the canvas is 820×420 by default).
- The order in which you call `add_edge` for a given source determines the order DFS visits neighbors and therefore the edge classifications.

---

## Troubleshooting

- **`ModuleNotFoundError: No module named 'tkinter'`** — install Tkinter for your platform (see Prerequisites).
- **`_tkinter.TclError: no display name and no $DISPLAY environment variable`** — you are on a headless Linux environment. Run on a desktop session, or use an X server / VNC.
- **Window appears blank** — make sure you ran `python main.py` from the project root so that `graph.py`, `dfs.py`, and `visualizer.py` are importable.

---

## License

Add your preferred license here (MIT is a common default for educational projects).