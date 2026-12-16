---
id: 68
title: Boards and addresses
type: build
lang: python
week: 14
phase: 5
data: [company_register.csv, company_officers.csv]
skills: [bipartite networks, projection, links versus co-location]
minutes: 30
---
## Task

Companies are linked through the people who run them. The register lists every company; `company_officers.csv` lists who was director or owner of which company, and when.

The importer *Kreekhof Fresh Trading B.V.* has register number `72794893`.

1. Define `officers`: the sorted list of `person_id`s who were ever an officer of this company.
2. Define `linked`: every **other** company that has (or had) at least one of these persons as an officer, with the columns `register_number`, `name`, `person_id` (the shared officer) and `from_date`, sorted by `register_number`.
3. Define `n_same_address`: the number of other companies registered at the same `address_id` as Kreekhof Fresh Trading, and `n_address_only`: how many of those are **not** in `linked`.
4. Build a bipartite `networkx` graph `B` of persons and companies (an edge for every row of `company_officers`), and define `n_in_component`: the number of **companies** in the connected component that contains `72794893`.

## Starter

```python
import networkx as nx
import pandas as pd

reg = pd.read_csv("data/company_register.csv", dtype=str)
off = pd.read_csv("data/company_officers.csv", dtype=str)

officers = ...
linked = ...
n_same_address = ...
n_address_only = ...
B = ...
n_in_component = ...
```

## Solution

```python
import networkx as nx
import pandas as pd

reg = pd.read_csv("data/company_register.csv", dtype=str)
off = pd.read_csv("data/company_officers.csv", dtype=str)
KF = "72794893"

officers = sorted(off.loc[off["register_number"] == KF, "person_id"].unique())

linked = (off[off["person_id"].isin(officers) & (off["register_number"] != KF)]
          .merge(reg[["register_number", "name"]], on="register_number", how="left", validate="many_to_one")
          [["register_number", "name", "person_id", "from_date"]]
          .sort_values("register_number").reset_index(drop=True))

address = reg.loc[reg["register_number"] == KF, "address_id"].iloc[0]
same = reg[(reg["address_id"] == address) & (reg["register_number"] != KF)]
n_same_address = len(same)
n_address_only = int((~same["register_number"].isin(linked["register_number"])).sum())

B = nx.Graph()
B.add_nodes_from(("C" + r for r in reg["register_number"]), kind="company")
B.add_nodes_from(("P" + p for p in off["person_id"].unique()), kind="person")
B.add_edges_from(("P" + p, "C" + r) for p, r in off[["person_id", "register_number"]].itertuples(index=False))
component = nx.node_connected_component(B, "C" + KF)
n_in_component = sum(1 for n in component if B.nodes[n]["kind"] == "company")
print(officers)
print(linked)
print(n_same_address, n_address_only, n_in_component)
```

## Check

```python
c.collection("officers")
c.frame("linked", cols=["register_number", "name", "person_id", "from_date"])
c.value("n_same_address")
c.value("n_address_only")
c.value("n_in_component", msg="Count only the company nodes in the component.")
```

## Wrong: current officers only

```python
import networkx as nx
import pandas as pd
reg = pd.read_csv("data/company_register.csv", dtype=str)
off = pd.read_csv("data/company_officers.csv", dtype=str)
now = off[off["to_date"].isna()]
officers = sorted(now.loc[now["register_number"] == "72794893", "person_id"].unique())
linked = now[now["person_id"].isin(officers) & (now["register_number"] != "72794893")].merge(reg[["register_number", "name"]], on="register_number")[["register_number", "name", "person_id", "from_date"]].sort_values("register_number").reset_index(drop=True)
a = reg.loc[reg["register_number"] == "72794893", "address_id"].iloc[0]
same = reg[(reg["address_id"] == a) & (reg["register_number"] != "72794893")]
n_same_address = len(same)
n_address_only = int((~same["register_number"].isin(linked["register_number"])).sum())
B = nx.Graph()
B.add_edges_from(("P" + p, "C" + r) for p, r in now[["person_id", "register_number"]].itertuples(index=False))
n_in_component = sum(1 for n in nx.node_connected_component(B, "C72794893") if n.startswith("C"))
```

## Wrong: persons and companies in one id space

```python
import networkx as nx
import pandas as pd
reg = pd.read_csv("data/company_register.csv", dtype=str)
off = pd.read_csv("data/company_officers.csv", dtype=str)
officers = sorted(off.loc[off["register_number"] == "72794893", "person_id"].unique())
linked = off[off["person_id"].isin(officers) & (off["register_number"] != "72794893")].merge(reg[["register_number", "name"]], on="register_number")[["register_number", "name", "person_id", "from_date"]].sort_values("register_number").reset_index(drop=True)
a = reg.loc[reg["register_number"] == "72794893", "address_id"].iloc[0]
same = reg[(reg["address_id"] == a) & (reg["register_number"] != "72794893")]
n_same_address = len(same)
n_address_only = int((~same["register_number"].isin(linked["register_number"])).sum())
B = nx.from_pandas_edgelist(off, "person_id", "register_number")
n_in_component = len(nx.node_connected_component(B, "72794893"))
```

## Hints

1. "Ever an officer" means: ignore `to_date`.
2. In a bipartite graph, give the two kinds of nodes different names (a prefix `P` and `C`) and an attribute `kind`, so you can count them separately.
3. `nx.node_connected_component(B, node)` returns the set of nodes in that node's component.

## Explanation

Two of the importer's officers matter: the current director, who sits on the board of about a dozen companies at the same business centre, and a former director who left six weeks after the company was set up. Former officers are easy to miss when you only look at the current board; in company investigations they are often the most informative.

The address is the opposite case. Forty-nine companies share it, and most of them have nothing to do with each other: it is a business centre that rents out mail addresses. A shared address is a **location**, not a **link**. Treat it like a shared mast in telecom data: a reason to look, never a conclusion.
