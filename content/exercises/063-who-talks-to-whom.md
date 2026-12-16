---
id: 63
title: Who talks to whom
type: build
lang: python
week: 13
phase: 5
data: [cdr_provider_a.csv, cdr_provider_b.csv, cdr_provider_c.xlsx]
skills: [edge lists, networkx, degree, duplicate events]
minutes: 30
---
## New

**networkx** (`import networkx as nx`) handles networks: who is connected to whom.

```python
G = nx.Graph()
G.add_edge("A", "B", weight=3)
G.degree("A")                 # number of connections
nx.connected_components(G)    # groups that are linked to each other
```

`nx.from_pandas_edgelist(df, "a_number", "b_number")` builds a network straight from a table. See the reference note on networks.

## Task

Phase V is about networks, money and text. The setup prepares `calls`: the three providers in one table, with the method of "Three providers, one table" (and provider B's duplicate delivery removed). Look at it first.

Build the **contact network**: every phone number is a node; two numbers are connected if they had at least one voice call or sms.

1. When two *targets* talk to each other, the same event is in the data twice: once from each side. Remove those doubles: an event is the same if it has the same pair of numbers (in either order), the same `start_local` and the same `event_type`. Define `n_events`: the number of distinct voice and sms events.
2. Define `edges`: a DataFrame with columns `a`, `b` (the two numbers, `a` alphabetically first) and `weight` (number of distinct events), sorted by `weight` from high to low, then `a`, `b`.
3. Build an undirected `networkx` graph `G` from `edges`, and define `top_degree`: the five numbers with the most **different contacts**, as a DataFrame with columns `number` and `degree`, sorted by `degree` from high to low, then by `number`.

## Setup

```python
from casebook import load_calls

calls = load_calls()
```

## Starter

```python
import networkx as nx
import pandas as pd

print(calls.head())
print(calls["event_type"].value_counts())

n_events = ...
edges = ...
G = ...
top_degree = ...
```

## Solution

```python
import networkx as nx
import pandas as pd

ev = calls[calls["event_type"] != "data"].copy()
ev["a"] = ev[["target", "other"]].min(axis=1)
ev["b"] = ev[["target", "other"]].max(axis=1)
ev = ev.drop_duplicates(["a", "b", "start_local", "event_type"])
n_events = len(ev)

edges = (ev.groupby(["a", "b"]).size().reset_index(name="weight")
           .sort_values(["weight", "a", "b"], ascending=[False, True, True])
           .reset_index(drop=True))

G = nx.from_pandas_edgelist(edges, "a", "b", edge_attr="weight")
deg = pd.DataFrame(G.degree(), columns=["number", "degree"])
top_degree = deg.sort_values(["degree", "number"], ascending=[False, True]).head(5).reset_index(drop=True)
print(n_events, G.number_of_nodes(), G.number_of_edges())
print(top_degree)
```

## Check

```python
c.value("n_events", msg="Remove the events that appear twice because both numbers are targets.")
c.frame("edges", order=True)
c.ok(hasattr(U.get("G"), "degree") and U["G"].number_of_edges() == S["G"].number_of_edges(),
     "The graph has the right number of edges.", "`G` should be a networkx graph with one edge per pair in `edges`.", "value")
c.frame("top_degree", order=True)
```

## Wrong: doubles left in

```python
import networkx as nx
import pandas as pd
ev = calls[calls["event_type"] != "data"].copy()
ev["a"] = ev[["target", "other"]].min(axis=1)
ev["b"] = ev[["target", "other"]].max(axis=1)
n_events = len(ev)
edges = ev.groupby(["a", "b"]).size().reset_index(name="weight").sort_values(["weight", "a", "b"], ascending=[False, True, True]).reset_index(drop=True)
G = nx.from_pandas_edgelist(edges, "a", "b", edge_attr="weight")
deg = pd.DataFrame(G.degree(), columns=["number", "degree"])
top_degree = deg.sort_values(["degree", "number"], ascending=[False, True]).head(5).reset_index(drop=True)
```

## Wrong: direction kept, so pairs split in two

```python
import networkx as nx
import pandas as pd
ev = calls[calls["event_type"] != "data"].copy()
ev["a"], ev["b"] = ev["target"], ev["other"]
ev = ev.drop_duplicates(["a", "b", "start_local", "event_type"])
n_events = len(ev)
edges = ev.groupby(["a", "b"]).size().reset_index(name="weight").sort_values(["weight", "a", "b"], ascending=[False, True, True]).reset_index(drop=True)
G = nx.from_pandas_edgelist(edges, "a", "b", edge_attr="weight")
deg = pd.DataFrame(G.degree(), columns=["number", "degree"])
top_degree = deg.sort_values(["degree", "number"], ascending=[False, True]).head(5).reset_index(drop=True)
```

## Hints

1. Put each pair in a fixed order: the smaller number in `a`, the larger in `b`. Row-wise `min` and `max` over the two columns do that.
2. Then `drop_duplicates` on the pair, the time and the type.
3. `nx.from_pandas_edgelist(edges, "a", "b", edge_attr="weight")`; `G.degree()` gives `(node, degree)` pairs.

## Explanation

An edge list is the bridge between tables and networks: one row per relation, with a weight. The two decisions you made here come back in every network you build. **Direction**: a call from A to B and one from B to A are the same relation for "who knows whom", but not for "who gives instructions". **Duplicates**: when both ends are targets, each event is delivered twice, and every count involving targets is inflated unless you remove them.

Degree counts *different* contacts, not calls. A number with high degree is a hub; whether it is an important one is another question: a pizza shop has a high degree too.
