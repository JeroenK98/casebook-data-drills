---
title: Networks from records
topic: networks
---
**Edge list first.** One row per relation with a weight:

```python
ev["a"] = ev[["target", "other"]].min(axis=1)
ev["b"] = ev[["target", "other"]].max(axis=1)
ev = ev.drop_duplicates(["a", "b", "start_local", "event_type"])   # both ends requested
edges = ev.groupby(["a", "b"]).size().reset_index(name="weight")
G = nx.from_pandas_edgelist(edges, "a", "b", edge_attr="weight")
```

**Decisions to state.**

- Direction: undirected for "who knows whom", directed (`nx.DiGraph`) for money and instructions.
- Duplicates: an event between two targets is delivered twice.
- Which events: voice and sms; data sessions have no other party.
- The boundary: the graph only contains the requested numbers' contacts. A missing link may be a missing request.

**Measures.**

| Question | Measure |
| --- | --- |
| Who has many contacts? | degree (`G.degree()`) |
| Who connects groups? | betweenness (`nx.betweenness_centrality(G)`) |
| How are two numbers connected? | `nx.shortest_path(G, a, b)` |
| Same circle of contacts? | Jaccard: `len(A & B) / len(A \| B)` |
| Which groups? | connected components, communities |

**Weights in paths are distances.** A high call count means a close tie, so use `1 / weight` as the distance, or no weight at all.

**Bipartite graphs.** Persons and companies are two kinds of nodes: give them prefixes and a `kind` attribute. A shared address is not a link between companies.

Documentation: [networkx](https://networkx.org/documentation/stable/reference/index.html).
