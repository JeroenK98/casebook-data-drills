---
id: 66
title: Same person, new number?
type: build
lang: python
week: 14
phase: 5
data: [cdr_provider_a.csv, cdr_provider_b.csv, cdr_provider_c.xlsx]
skills: [Jaccard similarity, activity periods, pairwise comparison]
minutes: 30
---
## Task

When someone drops a number and starts a new one, two things are typical: the old number stops shortly before the new one starts, and the new number calls **the same people**.

Using `calls` (voice and sms), for every **target**:

1. Define `periods`: columns `target`, `first`, `last` (the first and last event, as text `yyyy-mm-dd`) and `n_contacts` (different other numbers), sorted by `first`, then `target`.
2. For every ordered pair (`old`, `new`) of targets where `new` starts **after** `old` ends, but at most 7 days later, compute the **Jaccard similarity** of their contact sets: the size of the intersection divided by the size of the union. Define `successions`: columns `old`, `new`, `gap_days` (days from the last day of `old` to the first day of `new`) and `jaccard` (rounded to 3 decimals), sorted by `jaccard` from high to low, then `old`.

## Setup

```python
from casebook import load_calls

calls = load_calls()
```

## Starter

```python
import pandas as pd

periods = ...
successions = ...
```

## Solution

```python
import pandas as pd

ev = calls[calls["event_type"] != "data"]
ev = ev.assign(day=ev["start_local"].dt.normalize())

per = ev.groupby("target").agg(first=("day", "min"), last=("day", "max"), n_contacts=("other", "nunique")).reset_index()
contacts = ev.groupby("target")["other"].apply(set).to_dict()

rows = []
for o in per.itertuples():
    for n in per.itertuples():
        gap = (n.first - o.last).days
        if o.target != n.target and 0 < gap <= 7:
            a, b = contacts[o.target], contacts[n.target]
            rows.append((o.target, n.target, gap, round(len(a & b) / len(a | b), 3)))
successions = (pd.DataFrame(rows, columns=["old", "new", "gap_days", "jaccard"])
                 .sort_values(["jaccard", "old"], ascending=[False, True]).reset_index(drop=True))

periods = per.assign(first=per["first"].dt.strftime("%Y-%m-%d"), last=per["last"].dt.strftime("%Y-%m-%d"))
periods = periods.sort_values(["first", "target"]).reset_index(drop=True)
print(periods)
print(successions)
```

## Check

```python
c.frame("periods", order=True)
c.frame("successions", tol=1e-3, rows_msg="Pairs where the new number starts 1 to 7 days after the old one's last day.")
```

## Wrong: overlapping periods allowed

```python
import pandas as pd
ev = calls[calls["event_type"] != "data"]
ev = ev.assign(day=ev["start_local"].dt.normalize())
per = ev.groupby("target").agg(first=("day", "min"), last=("day", "max"), n_contacts=("other", "nunique")).reset_index()
ct = ev.groupby("target")["other"].apply(set).to_dict()
rows = []
for o in per.itertuples():
    for n in per.itertuples():
        g = (n.first - o.last).days
        if o.target != n.target and g <= 7 and n.first > o.first:
            rows.append((o.target, n.target, g, round(len(ct[o.target] & ct[n.target]) / len(ct[o.target] | ct[n.target]), 3)))
successions = pd.DataFrame(rows, columns=["old", "new", "gap_days", "jaccard"]).sort_values(["jaccard", "old"], ascending=[False, True]).reset_index(drop=True)
periods = per.assign(first=per["first"].dt.strftime("%Y-%m-%d"), last=per["last"].dt.strftime("%Y-%m-%d")).sort_values(["first", "target"]).reset_index(drop=True)
```

## Wrong: overlap divided by the smaller set

```python
import pandas as pd
ev = calls[calls["event_type"] != "data"]
ev = ev.assign(day=ev["start_local"].dt.normalize())
per = ev.groupby("target").agg(first=("day", "min"), last=("day", "max"), n_contacts=("other", "nunique")).reset_index()
ct = ev.groupby("target")["other"].apply(set).to_dict()
rows = []
for o in per.itertuples():
    for n in per.itertuples():
        g = (n.first - o.last).days
        if o.target != n.target and 0 < g <= 7:
            a, b = ct[o.target], ct[n.target]
            rows.append((o.target, n.target, g, round(len(a & b) / min(len(a), len(b)), 3)))
successions = pd.DataFrame(rows, columns=["old", "new", "gap_days", "jaccard"]).sort_values(["jaccard", "old"], ascending=[False, True]).reset_index(drop=True)
periods = per.assign(first=per["first"].dt.strftime("%Y-%m-%d"), last=per["last"].dt.strftime("%Y-%m-%d")).sort_values(["first", "target"]).reset_index(drop=True)
```

## Hints

1. `groupby("target")["other"].apply(set)` gives each target's contact set.
2. Compare every target with every other in two loops (there are only 19), and keep pairs where `0 < gap <= 7`.
3. Jaccard = `len(a & b) / len(a | b)`: 1 means the same contacts, 0 means none in common.

## Explanation

Three pairs stand out: one number stops, another starts a day later, with exactly the same contacts. Chained together, they form one line of four numbers from January to June. Combined with what you found in "Phones that changed SIM", where two of these changes happened in the same handset, this is a strong indication of one user.

Note the requested periods: some numbers were only requested for one or two months, so their "last event" may be the end of the request, not the end of their use. A succession found this way should be checked against the subscription dates, which do show when a number really stopped.

Jaccard is strict: it penalises a new number for every new contact. Dividing by the smaller set (the second wrong answer) is a different measure, the overlap coefficient, which is 1 whenever one set is inside the other, even if the larger set has a hundred extra contacts.
