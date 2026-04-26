"""Pure Depth-First Search.

The core algorithm `dfs(graph, ...)` is written to read like the textbook
pseudocode:

    DFS-Wrapper(G):
        for all u in V: mark unvisited, parent = None
        for all unvisited s: DFS-Visit(s)

    DFS-Visit(s):
        time += 1; discovered[s] = time
        for v in neighbors(s):
            if v is unvisited:
                parent[v] = s
                DFS-Visit(v)
        time += 1; finished[s] = time

Everything the visualizer needs on top of the bare algorithm — edge
classification and per-step event emission — is factored out:

    * `classify_edge(...)` is a pure function over the (discovered, finished)
      time tables.
    * `dfs(...)` accepts optional `on_visit / on_edge / on_end / on_finish`
      callbacks so observers can hook in without polluting the algorithm.
    * `dfs_events(graph)` is a thin adapter that turns those callbacks into
      a stream of typed event dicts for the UI.
"""

from typing import Callable

# ---------------------------------------------------------------------------
# Public constants
# ---------------------------------------------------------------------------

# Event tags used by `dfs_events`
VISIT = "visit"                  # node just discovered
FINISH = "finish"                # node's recursion returned
END_RECURSION = "end_recursion"  # explicit "no more neighbors" signal before finish
EDGE = "edge"                    # edge classified during traversal

# Edge classifications
TREE = "tree"
BACK = "back"
FORWARD = "forward"
CROSS = "cross"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def classify_edge(u, v, discovered, finished):
    """Classify edge (u -> v) given current discovery/finish times.

        - v not yet discovered           => TREE     (DFS will recurse into it)
        - v discovered, not yet finished => BACK     (v is an ancestor on the stack)
        - v finished, discovered[u] < discovered[v] => FORWARD (v is a descendant)
        - otherwise                      => CROSS    (v is in a different subtree)
    """
    if v not in discovered:  # v is visited first time so edge is normal TREEE
        return TREE
    if v not in finished:  #this means v was already discovered  before but not finished
        return BACK        # since it is once again  being discovered this is back -loop
    if discovered[u] < discovered[v]:  # it is not a tree and it is not a loop, so it is
        return FORWARD            # either FORWARD or CROSS . Since parent u was discovered
                                  # before child and child is also finished, this is forward.
    return CROSS


def _noop(*_args, **_kwargs):
    """Default callback — does nothing. Lets `dfs` stay free of `if cb:` checks."""


# ---------------------------------------------------------------------------
# Core algorithm
# ---------------------------------------------------------------------------

def dfs(graph,
        on_visit: Callable = _noop,
        on_edge: Callable = _noop,
        on_end: Callable = _noop,
        on_finish: Callable = _noop):
    """Run DFS on `graph`. Returns (discovered, finished, parent).

    The body of `visit` below is the textbook DFS — discover, recurse into
    unvisited neighbors, finish — with callbacks invoked at each step so an
    observer (like the visualizer) can react without the algorithm needing
    to know it's being watched.
    """
    discovered = {}
    finished = {}
    parent = {u: None for u in graph.vertices()}
    time = 0

    def visit(node):
        nonlocal time  # this says  do not create a new time variable it is already created

        # discover
        time += 1
        discovered[node] = time
        on_visit(node, time, discovered, finished)

        # recurse into unvisited neighbors; report every edge we look at
        for v in graph.neighbors(node):
            kind = classify_edge(node, v, discovered, finished)
            on_edge(node, v, kind)
            if kind == TREE:
                parent[v] = node
                visit(v)                    # this is the recursive part

        # finish
        on_end(node)
        time += 1
        finished[node] = time
        on_finish(node, parent[node], time, discovered, finished)

    for s in graph.vertices():
        if s not in discovered:
            visit(s)

    return discovered, finished, parent


# ---------------------------------------------------------------------------
# Event-stream adapter (used by the visualizer)
# ---------------------------------------------------------------------------

def dfs_events(graph):
    """Yield a stream of typed event dicts describing a DFS of `graph`.

    Each event is a dict with a `type` key — one of VISIT, EDGE,
    END_RECURSION, FINISH. The visualizer iterates these to drive its
    animation; tests or scripts can consume them too.
    """
    events = []

    def on_visit(node, t, discovered, finished):
        events.append({
            "type": VISIT, "node": node, "time": t,
            # snapshot — consumers must see state as it was at this step
            "discovered": dict(discovered),
            "finished": dict(finished),
        })

    def on_edge(u, v, kind):
        events.append({"type": EDGE, "u": u, "v": v, "kind": kind})

    def on_end(node):
        events.append({"type": END_RECURSION, "node": node})

    def on_finish(node, parent_of_node, t, discovered, finished):
        events.append({
            "type": FINISH, "node": node, "parent": parent_of_node, "time": t,
            "discovered": dict(discovered),
            "finished": dict(finished),
        })

    dfs(graph, on_visit=on_visit, on_edge=on_edge,
        on_end=on_end, on_finish=on_finish)
    yield from events
