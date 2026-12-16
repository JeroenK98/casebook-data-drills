---
id: 70
title: Two hops
type: build
lang: python
week: 15
phase: 5
data: [bank_a_transactions.csv, bank_b_transactions.csv]
skills: [directed graphs, successors, cycles, following money]
minutes: 35
---
## Task

Follow the money from the importer's account `NL46VELD8539911010` (bank A), using **transfers** in both banks combined (bank A channels `transfer` and `international transfer`; bank B `Mutatiesoort` `Overschrijving`), with duplicates across the banks removed.

1. Build a directed graph `G`: an edge from sender to receiver, with attribute `amount` = the total transferred.
2. Define `hop1`: the accounts that received transfers from the importer: columns `iban` and `amount`, sorted by `amount` from high to low, then `iban`.
3. Define `n_hop2`: the number of **different** accounts that received transfers from a `hop1` account, not counting the importer itself and not counting accounts that are already in `hop1`.
4. Define `cycles`: all simple cycles of at most 3 accounts that include the importer, each as a list starting with the importer's IBAN, sorted.

## Starter

```python
import networkx as nx
import pandas as pd

a = pd.read_csv("data/bank_a_transactions.csv")
b = pd.read_csv("data/bank_b_transactions.csv", sep=";", dtype=str)
KF = "NL46VELD8539911010"

G = ...
hop1 = ...
n_hop2 = ...
cycles = ...
```

## Solution

```python
import networkx as nx
import pandas as pd

a = pd.read_csv("data/bank_a_transactions.csv")
b = pd.read_csv("data/bank_b_transactions.csv", sep=";", dtype=str)
KF = "NL46VELD8539911010"

A = a[a["channel"].isin(["transfer", "international transfer"])][["transaction_id", "from_iban", "to_iban", "amount_eur"]]
bt = b[b["Mutatiesoort"] == "Overschrijving"]
B = pd.DataFrame({
    "transaction_id": bt["Referentie"],
    "from_iban": bt["Tegenrekening"].where(bt["Af_Bij"] == "Bij", bt["Rekening"]),
    "to_iban": bt["Rekening"].where(bt["Af_Bij"] == "Bij", bt["Tegenrekening"]),
    "amount_eur": bt["Bedrag"].str.replace(".", "", regex=False).str.replace(",", ".", regex=False).astype(float),
})
t = pd.concat([A, B]).drop_duplicates("transaction_id").dropna(subset=["from_iban", "to_iban"])

edges = t.groupby(["from_iban", "to_iban"])["amount_eur"].sum().reset_index(name="amount")
G = nx.from_pandas_edgelist(edges, "from_iban", "to_iban", edge_attr="amount", create_using=nx.DiGraph)

hop1 = (pd.DataFrame([(n, G[KF][n]["amount"]) for n in G.successors(KF)], columns=["iban", "amount"])
          .sort_values(["amount", "iban"], ascending=[False, True]).reset_index(drop=True))
hop1["amount"] = hop1["amount"].round(2)

first = set(hop1["iban"])
second = set()
for n in first:
    second |= set(G.successors(n))
n_hop2 = len(second - first - {KF})


# cycles through the importer of length 2 and 3: out to s, (on to t,) and back
cycles = []
for s_ in G.successors(KF):
    if G.has_edge(s_, KF):
        cycles.append([KF, s_])
    for t_ in G.successors(s_):
        if t_ not in (KF, s_) and G.has_edge(t_, KF):
            cycles.append([KF, s_, t_])
cycles = sorted(cycles)
print(hop1)
print(n_hop2)
print(cycles)
```

## Check

```python
c.ok(U.get("G") is not None and hasattr(U["G"], "successors") and U["G"].is_directed(), "`G` is a directed graph.", "`G` should be a directed networkx graph (`create_using=nx.DiGraph`).", "type")
c.frame("hop1", order=True, tol=1e-6)
c.value("n_hop2")
c.value("cycles", msg="Each cycle as a list starting with the importer's IBAN; the list of cycles sorted.")
```

## Wrong: an undirected graph

```python
import networkx as nx
import pandas as pd
a = pd.read_csv("data/bank_a_transactions.csv")
b = pd.read_csv("data/bank_b_transactions.csv", sep=";", dtype=str)
KF = "NL46VELD8539911010"
A = a[a["channel"].isin(["transfer", "international transfer"])][["transaction_id", "from_iban", "to_iban", "amount_eur"]]
bt = b[b["Mutatiesoort"] == "Overschrijving"]
B = pd.DataFrame({"transaction_id": bt["Referentie"], "from_iban": bt["Tegenrekening"].where(bt["Af_Bij"] == "Bij", bt["Rekening"]), "to_iban": bt["Rekening"].where(bt["Af_Bij"] == "Bij", bt["Tegenrekening"]), "amount_eur": bt["Bedrag"].str.replace(".", "", regex=False).str.replace(",", ".", regex=False).astype(float)})
t = pd.concat([A, B]).drop_duplicates("transaction_id").dropna(subset=["from_iban", "to_iban"])
e = t.groupby(["from_iban", "to_iban"])["amount_eur"].sum().reset_index(name="amount")
G = nx.from_pandas_edgelist(e, "from_iban", "to_iban", edge_attr="amount")
hop1 = pd.DataFrame([(n, G[KF][n]["amount"]) for n in G.neighbors(KF)], columns=["iban", "amount"]).sort_values(["amount", "iban"], ascending=[False, True]).reset_index(drop=True)
hop1["amount"] = hop1["amount"].round(2)
f = set(hop1["iban"]); s = set()
for n in f:
    s |= set(G.neighbors(n))
n_hop2 = len(s - f - {KF})
cycles = []
```

## Wrong: duplicates across banks kept

```python
import networkx as nx
import pandas as pd
a = pd.read_csv("data/bank_a_transactions.csv")
b = pd.read_csv("data/bank_b_transactions.csv", sep=";", dtype=str)
KF = "NL46VELD8539911010"
A = a[a["channel"].isin(["transfer", "international transfer"])][["transaction_id", "from_iban", "to_iban", "amount_eur"]]
bt = b[b["Mutatiesoort"] == "Overschrijving"]
B = pd.DataFrame({"transaction_id": bt["Referentie"], "from_iban": bt["Tegenrekening"].where(bt["Af_Bij"] == "Bij", bt["Rekening"]), "to_iban": bt["Rekening"].where(bt["Af_Bij"] == "Bij", bt["Tegenrekening"]), "amount_eur": bt["Bedrag"].str.replace(".", "", regex=False).str.replace(",", ".", regex=False).astype(float)})
t = pd.concat([A, B]).dropna(subset=["from_iban", "to_iban"])
e = t.groupby(["from_iban", "to_iban"])["amount_eur"].sum().reset_index(name="amount")
G = nx.from_pandas_edgelist(e, "from_iban", "to_iban", edge_attr="amount", create_using=nx.DiGraph)
hop1 = pd.DataFrame([(n, G[KF][n]["amount"]) for n in G.successors(KF)], columns=["iban", "amount"]).sort_values(["amount", "iban"], ascending=[False, True]).reset_index(drop=True)
hop1["amount"] = hop1["amount"].round(2)
f = set(hop1["iban"]); s = set()
for n in f:
    s |= set(G.successors(n))
n_hop2 = len(s - f - {KF})
cycles = sorted([[KF, x] for x in G.successors(KF) if G.has_edge(x, KF)] + [[KF, x, y] for x in G.successors(KF) for y in G.successors(x) if y not in (KF, x) and G.has_edge(y, KF)])
```

## Hints

1. Bring both banks into the same columns (`transaction_id`, `from_iban`, `to_iban`, `amount_eur`), keep only transfers, concatenate and drop duplicate ids.
2. `nx.from_pandas_edgelist(..., create_using=nx.DiGraph)` makes a directed graph; `G.successors(node)` gives the accounts it paid.
3. A cycle of at most 3 accounts through the importer is: importer → s → importer, or importer → s → t → importer. Two nested loops over `successors` with `G.has_edge(..., KF)` find them all. (`nx.simple_cycles(G, length_bound=3)` does this for the whole graph, but on 2,000 accounts it is slow in the browser.)

## Explanation

Money has a direction, so the graph must have one. In an undirected graph, "who paid whom" and "who was paid by whom" merge, and the importer's suppliers and customers become one list.

The first hop is informative: the shipper abroad, a car dealer, a few private persons, each receiving round amounts at regular intervals. The second hop is mostly everyday spending. Money that disappears into ordinary life after one hop is typical of payment for services rather than layering.

The one short cycle shows a different lesson: the importer and two other companies pay each other in a circle. Cycles are a classic warning sign in money laundering, but between companies in the same trade they are also simply business. Look at amounts and timing before calling a cycle suspicious.
