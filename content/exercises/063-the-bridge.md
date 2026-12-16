---
id: 63
title: The bridge
type: build
lang: python
week: 13
phase: 5
data: [cdr_provider_a.csv, cdr_provider_b.csv, cdr_provider_c.xlsx]
skills: [shortest paths, betweenness centrality, components]
minutes: 25
---
## Task

In a network, some nodes connect groups that would otherwise be apart. Using the contact graph `G` (built for you in the setup, as in "Who talks to whom"):

1. Define `path`: the shortest path (a list of numbers) from `+31609876972` to `+31607117944`, and `hops`: its length in edges.
2. Define `top_between`: the five nodes with the highest **betweenness centrality** (unweighted, normalised, the networkx default), as a DataFrame with columns `number` and `betweenness` (rounded to 4 decimals), sorted from high to low.
3. Remove the node with the highest betweenness from a **copy** of the graph. Define `n_components_before` and `n_components_after`: the number of connected components before and after.

## Setup

```python
import networkx as nx
import pandas as pd
from casebook import load_calls

calls = load_calls()
_ev = calls[calls["event_type"] != "data"].copy()
_ev["a"] = _ev[["target", "other"]].min(axis=1)
_ev["b"] = _ev[["target", "other"]].max(axis=1)
_ev = _ev.drop_duplicates(["a", "b", "start_local", "event_type"])
edges = _ev.groupby(["a", "b"]).size().reset_index(name="weight")
G = nx.from_pandas_edgelist(edges, "a", "b", edge_attr="weight")
```

## Starter

```python
import networkx as nx
import pandas as pd

print(G.number_of_nodes(), G.number_of_edges())

path = ...
hops = ...
top_between = ...
n_components_before = ...
n_components_after = ...
```

## Solution

```python
import networkx as nx
import pandas as pd

path = nx.shortest_path(G, "+31609876972", "+31607117944")
hops = len(path) - 1

bc = nx.betweenness_centrality(G)
top_between = (pd.DataFrame(list(bc.items()), columns=["number", "betweenness"])
                 .sort_values(["betweenness", "number"], ascending=[False, True])
                 .head(5).reset_index(drop=True))
top_between["betweenness"] = top_between["betweenness"].round(4)

n_components_before = nx.number_connected_components(G)
H = G.copy()
H.remove_node(top_between["number"].iloc[0])
n_components_after = nx.number_connected_components(H)
print(path, hops)
print(top_between)
print(n_components_before, n_components_after)
```

## Check

```python
c.value("hops")
c.ok(isinstance(U.get("path"), list) and len(U["path"]) == len(S["path"]) and U["path"][0] == "+31609876972" and U["path"][-1] == "+31607117944"
     and all(U["G"].has_edge(x, y) for x, y in zip(U["path"], U["path"][1:])),
     "`path` is a shortest path.", "`path` should be a list of numbers from the first to the last, each pair connected, as short as possible.", "value")
c.frame("top_between", order=True, tol=1e-3)
c.value("n_components_before")
c.value("n_components_after", msg="Remove the node from a copy of the graph, then count the components.")
```

## Wrong: weights used as distances

```python
import networkx as nx
import pandas as pd
path = nx.shortest_path(G, "+31609876972", "+31607117944", weight="weight")
hops = len(path) - 1
bc = nx.betweenness_centrality(G, weight="weight")
top_between = pd.DataFrame(list(bc.items()), columns=["number", "betweenness"]).sort_values(["betweenness", "number"], ascending=[False, True]).head(5).reset_index(drop=True)
top_between["betweenness"] = top_between["betweenness"].round(4)
n_components_before = nx.number_connected_components(G)
H = G.copy()
H.remove_node(top_between["number"].iloc[0])
n_components_after = nx.number_connected_components(H)
```

## Wrong: degree instead of betweenness

```python
import networkx as nx
import pandas as pd
path = nx.shortest_path(G, "+31609876972", "+31607117944")
hops = len(path) - 1
dc = nx.degree_centrality(G)
top_between = pd.DataFrame(list(dc.items()), columns=["number", "betweenness"]).sort_values(["betweenness", "number"], ascending=[False, True]).head(5).reset_index(drop=True)
top_between["betweenness"] = top_between["betweenness"].round(4)
n_components_before = nx.number_connected_components(G)
H = G.copy()
H.remove_node(top_between["number"].iloc[0])
n_components_after = nx.number_connected_components(H)
```

## Hints

1. `nx.shortest_path(G, source, target)` returns the list of nodes. Without `weight=`, every edge counts as 1.
2. `nx.betweenness_centrality(G)` returns a dictionary `{node: value}`.
3. `G.copy()`, then `remove_node`, then `nx.number_connected_components`.

## Explanation

Betweenness measures how often a node lies on the shortest paths between other nodes: a broker, a gatekeeper, a bridge. Removing a node with high betweenness can split the network, which shows how much the groups depend on it.

Be careful with weights. In `networkx`, a weight in a path calculation is a *distance*: a large weight makes an edge *longer*. But your weights count calls, so a large weight means a *closer* tie. Using them as distances turns the meaning upside down. If you want weighted paths, use `1 / weight` as the distance.

Centrality ranks positions in *this* graph, which only contains the targets' contacts. A node that looks like a bridge may only seem so because the other side of the network was never requested.
