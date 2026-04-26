"""Tkinter visualizer for DFS.

This file owns all rendering and UI. It consumes the event stream from
`dfs.dfs_events` and updates the canvas accordingly. The DFS logic
itself lives in `dfs.py` and has no knowledge of Tk.
"""

import math
import tkinter as tk

import dfs

# --- colors -------------------------------------------------------------
UNVISITED = "white"
DISCOVERED = "#ffd166"   # warm yellow: on the stack
FINISHED = "#8ecae6"     # cool blue: recursion returned
ACTIVE_RING = "#e63946"  # red ring on the node currently being explored

EDGE_UNTRAVERSED = "white"
EDGE_BACK = "red"
EDGE_FORWARD = "blue"
EDGE_CROSS = "green"
# tree edges are not colored persistently — they stay white and only
# appear thicker while the algorithm is actively traversing them.

NODE_RADIUS = 22


class DFSVisualizer:
    def __init__(self, graph, target=None):
        self.graph = graph
        self.target = target  # optional node to search for; stops playback when found
        self.events = list(dfs.dfs_events(graph))
        self.index = 0  # next event to apply

        # state we render from
        self.node_state = {u: "unvisited" for u in graph.vertices()}
        self.active_node = None
        self.edge_state = {(u, v): "untraversed" for (u, v) in graph.edges()}
        # edge currently being traversed — drawn thicker for one step, then
        # cleared. Used for both descent (tree edge forward) and backtracking.
        self.active_edge = None
        self.discovered = {}
        self.finished = {}
        self.last_message = "Press Next Step to begin."
        self.found = False

        self._build_ui()
        self._redraw()

    # ----- UI scaffolding ------------------------------------------------
    def _build_ui(self):
        self.root = tk.Tk()
        title = "DFS Visualizer"
        if self.target:
            title += f"  —  searching for node {self.target!r}"
        self.root.title(title)

        self.canvas = tk.Canvas(self.root, width=820, height=420,
                                bg="#1d3557", highlightthickness=0)
        self.canvas.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        controls = tk.Frame(self.root)
        controls.pack(side=tk.TOP, fill=tk.X, padx=6, pady=6)

        tk.Button(controls, text="Next Step", width=12,
                  command=self.step).pack(side=tk.LEFT, padx=4)
        tk.Button(controls, text="Run to End", width=12,
                  command=self.run_to_end).pack(side=tk.LEFT, padx=4)
        tk.Button(controls, text="Reset", width=10,
                  command=self.reset).pack(side=tk.LEFT, padx=4)

        # event / status log
        self.status = tk.Label(self.root, text="", anchor="w",
                               font=("Consolas", 11), fg="#1d3557")
        self.status.pack(side=tk.TOP, fill=tk.X, padx=8)

        # discovered / finished tables
        tables = tk.Frame(self.root)
        tables.pack(side=tk.TOP, fill=tk.X, padx=8, pady=4)
        self.discovered_label = tk.Label(
            tables, text="", anchor="w", justify="left",
            font=("Consolas", 10), fg="#264653")
        self.discovered_label.pack(side=tk.TOP, fill=tk.X)
        self.finished_label = tk.Label(
            tables, text="", anchor="w", justify="left",
            font=("Consolas", 10), fg="#264653")
        self.finished_label.pack(side=tk.TOP, fill=tk.X)

        # legend
        legend = tk.Frame(self.root)
        legend.pack(side=tk.TOP, fill=tk.X, padx=8, pady=(4, 8))
        for text, color in [
            ("unvisited", UNVISITED),
            ("discovered (on stack)", DISCOVERED),
            ("finished", FINISHED),
            ("tree edge (white, thickens while traversed)", EDGE_UNTRAVERSED),
            ("back edge", EDGE_BACK),
            ("forward edge", EDGE_FORWARD),
            ("cross edge", EDGE_CROSS),
        ]:
            swatch = tk.Label(legend, text="   ", bg=color, relief="solid", bd=1)
            swatch.pack(side=tk.LEFT, padx=(6, 2))
            tk.Label(legend, text=text, font=("Consolas", 9)).pack(side=tk.LEFT)

    # ----- drawing -------------------------------------------------------
    def _redraw(self):
        self.canvas.delete("all")
        # edges first so nodes sit on top
        for (u, v) in self.graph.edges():
            self._draw_edge(u, v, self.edge_state[(u, v)])
        for u in self.graph.vertices():
            self._draw_node(u)
        self._refresh_text()

    def _draw_node(self, u):
        x, y = self.graph.positions[u]
        state = self.node_state[u]
        if state == "unvisited":
            fill = UNVISITED
        elif state == "discovered":
            fill = DISCOVERED
        else:
            fill = FINISHED
        outline = ACTIVE_RING if u == self.active_node else "black"
        width = 4 if u == self.active_node else 2
        self.canvas.create_oval(x - NODE_RADIUS, y - NODE_RADIUS,
                                x + NODE_RADIUS, y + NODE_RADIUS,
                                fill=fill, outline=outline, width=width)
        d = self.discovered.get(u, "")
        f = self.finished.get(u, "")
        label = str(u)
        if d or f:
            label = f"{u}\n{d}/{f}"
        self.canvas.create_text(x, y, text=label, font=("Consolas", 10, "bold"))

    def _draw_edge(self, u, v, state):
        x1, y1 = self.graph.positions[u]
        x2, y2 = self.graph.positions[v]
        # shorten endpoints so the arrow head sits on the node boundary
        dx, dy = x2 - x1, y2 - y1
        dist = math.hypot(dx, dy) or 1
        ux, uy = dx / dist, dy / dist
        sx, sy = x1 + ux * NODE_RADIUS, y1 + uy * NODE_RADIUS
        ex, ey = x2 - ux * NODE_RADIUS, y2 - uy * NODE_RADIUS

        color = {
            "untraversed": EDGE_UNTRAVERSED,
            "back": EDGE_BACK,
            "forward": EDGE_FORWARD,
            "cross": EDGE_CROSS,
        }[state]
        is_active = self.active_edge == (u, v)
        if is_active:
            width = 6
            arrow_shape = (16, 20, 7)
        else:
            width = 2 if state == "untraversed" else 3
            arrow_shape = (12, 14, 5)
        self.canvas.create_line(sx, sy, ex, ey, fill=color,
                                width=width, arrow=tk.LAST, arrowshape=arrow_shape)

    def _refresh_text(self):
        self.status.config(text=self.last_message)

        def fmt(table):
            if not table:
                return "(empty)"
            return "  ".join(f"{k}:{v}" for k, v in sorted(table.items(),
                                                           key=lambda kv: kv[1]))

        self.discovered_label.config(text="discovered[]  " + fmt(self.discovered))
        self.finished_label.config(text="finished[]    " + fmt(self.finished))

    # ----- playback ------------------------------------------------------
    def step(self):
        if self.index >= len(self.events):
            self.last_message = "DFS complete."
            self._refresh_text()
            return
        ev = self.events[self.index]
        self.index += 1
        self._apply(ev)
        self._redraw()

    def run_to_end(self):
        while self.index < len(self.events) and not self.found:
            ev = self.events[self.index]
            self.index += 1
            self._apply(ev)
        self._redraw()

    def reset(self):
        self.node_state = {u: "unvisited" for u in self.graph.vertices()}
        self.edge_state = {(u, v): "untraversed" for (u, v) in self.graph.edges()}
        # rebind to new dicts — do NOT .clear() these, because they may
        # still alias snapshot dicts inside the precomputed events list.
        self.discovered = {}
        self.finished = {}
        self.active_node = None
        self.active_edge = None
        self.index = 0
        self.found = False
        self.last_message = "Reset. Press Next Step to begin."
        self._redraw()

    def _apply(self, ev):
        # each step clears the previous traversal highlight so the thick
        # edge appears for exactly one step (descent or backtrack)
        self.active_edge = None
        t = ev["type"]
        if t == dfs.VISIT:
            u = ev["node"]
            self.node_state[u] = "discovered"
            self.active_node = u
            # copy the snapshot — the visualizer must never hold a reference
            # to a dict embedded in the precomputed events list, or reset()
            # could mutate it and corrupt later replays.
            self.discovered = dict(ev["discovered"])
            self.last_message = f"VISIT  {u}  (discovered={ev['time']})"
            if self.target is not None and u == self.target:
                self.found = True
                self.last_message += f"   \u2605 target {u!r} found — stopping."
        elif t == dfs.EDGE:
            u, v, kind = ev["u"], ev["v"], ev["kind"]
            if kind == dfs.TREE:
                # descent: highlight the edge we are walking across, but do
                # not assign a persistent color — tree edges stay white.
                self.active_edge = (u, v)
            else:
                self.edge_state[(u, v)] = kind
            self.last_message = f"EDGE   ({u} -> {v})  classified as {kind.upper()}"
        elif t == dfs.END_RECURSION:
            u = ev["node"]
            self.last_message = f"END    {u} has no more undiscovered neighbors — backtracking"
        elif t == dfs.FINISH:
            u = ev["node"]
            self.node_state[u] = "finished"
            self.finished = dict(ev["finished"])
            p = ev.get("parent")
            if p is not None:
                # backtracking across the tree edge parent -> u
                self.active_edge = (p, u)
                self.active_node = p
            else:
                self.active_node = None
            self.last_message = f"FINISH {u}  (finished={ev['time']})"

    # ----- main loop -----------------------------------------------------
    def run(self):
        self.root.mainloop()
