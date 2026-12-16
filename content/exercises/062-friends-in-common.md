---
id: 62
title: Friends in common
type: build
lang: python
week: 13
phase: 5
data: [cdr_provider_a.csv, cdr_provider_b.csv, cdr_provider_c.xlsx]
skills: [sets, intersections, pairwise comparison]
minutes: 25
---
## Task

Two numbers that never call each other can still belong to the same circle, if they share many contacts.

Using the contact network (voice and sms, doubles removed as in "Who talks to whom"), define:

1. `contacts`: a dictionary that maps each **target** number to the `set` of numbers it had contact with.
2. `common`: for every pair of targets, the number of shared contacts (not counting each other). A DataFrame with columns `t1`, `t2` (`t1` alphabetically first), `n_common` and `direct` (True if the two targets had contact with each other), only pairs with `n_common` at least 3, sorted by `n_common` from high to low, then `t1`, `t2`.

## Setup

```python
from casebook import load_calls

calls = load_calls()
```

## Starter

```python
from itertools import combinations

import pandas as pd

contacts = ...
common = ...
```

## Solution

```python
from itertools import combinations

import pandas as pd

ev = calls[calls["event_type"] != "data"].copy()
ev["a"] = ev[["target", "other"]].min(axis=1)
ev["b"] = ev[["target", "other"]].max(axis=1)
ev = ev.drop_duplicates(["a", "b", "start_local", "event_type"])

targets = sorted(calls["target"].unique())
contacts = {t: set() for t in targets}
for a, b in ev[["a", "b"]].drop_duplicates().itertuples(index=False):
    if a in contacts:
        contacts[a].add(b)
    if b in contacts:
        contacts[b].add(a)

rows = []
for t1, t2 in combinations(targets, 2):
    shared = (contacts[t1] & contacts[t2]) - {t1, t2}
    if len(shared) >= 3:
        rows.append((t1, t2, len(shared), t2 in contacts[t1]))
common = (pd.DataFrame(rows, columns=["t1", "t2", "n_common", "direct"])
            .sort_values(["n_common", "t1", "t2"], ascending=[False, True, True])
            .reset_index(drop=True))
print(common.head(15))
```

## Check

```python
c.ok(isinstance(U.get("contacts"), dict) and len(U["contacts"]) == len(S["contacts"]) and all(U["contacts"].get(k) == v for k, v in S["contacts"].items()),
     "`contacts` is right for every target.", "`contacts` should map each of the targets to the set of its contacts.", "value")
c.frame("common", order=True)
```

## Wrong: each other counted as a shared contact

```python
from itertools import combinations
import pandas as pd
ev = calls[calls["event_type"] != "data"].copy()
targets = sorted(calls["target"].unique())
contacts = {t: set() for t in targets}
for t, o in ev[["target", "other"]].drop_duplicates().itertuples(index=False):
    contacts[t].add(o)
    if o in contacts:
        contacts[o].add(t)
rows = []
for t1, t2 in combinations(targets, 2):
    s = contacts[t1] & contacts[t2] | ({t1, t2} if t2 in contacts[t1] else set())
    if len(s) >= 3:
        rows.append((t1, t2, len(s), t2 in contacts[t1]))
common = pd.DataFrame(rows, columns=["t1", "t2", "n_common", "direct"]).sort_values(["n_common", "t1", "t2"], ascending=[False, True, True]).reset_index(drop=True)
```

## Wrong: data sessions included

```python
from itertools import combinations
import pandas as pd
ev = calls.copy()
targets = sorted(calls["target"].unique())
contacts = {t: set(ev.loc[ev["target"] == t, "other"]) for t in targets}
for t in targets:
    for o in list(contacts[t]):
        if o in contacts:
            contacts[o].add(t)
rows = []
for t1, t2 in combinations(targets, 2):
    s = (contacts[t1] & contacts[t2]) - {t1, t2}
    if len(s) >= 3:
        rows.append((t1, t2, len(s), t2 in contacts[t1]))
common = pd.DataFrame(rows, columns=["t1", "t2", "n_common", "direct"]).sort_values(["n_common", "t1", "t2"], ascending=[False, True, True]).reset_index(drop=True)
```

## Hints

1. Python sets do the work: `s1 & s2` is the intersection, `s1 - {x, y}` removes elements.
2. `itertools.combinations(targets, 2)` gives every pair once.
3. Leave out data sessions: they have no other party, and an empty value in a set behaves like one more "contact" shared by everybody.

## Explanation

Shared contacts are evidence of a shared environment: family, colleagues, a club, or a network. The count alone says little; the question is always *which* contacts are shared, and whether they explain the overlap innocently.

The four prepaid numbers, which follow each other in time, share all their contacts. Numbers that are never active at the same time but have the same small circle of contacts are a classic pattern of one person changing numbers. That is the next exercise but one.
