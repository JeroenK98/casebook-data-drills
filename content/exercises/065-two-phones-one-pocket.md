---
id: 65
title: Two phones, one pocket
type: build
lang: python
week: 14
phase: 5
data: [cdr_provider_a.csv, cdr_provider_b.csv, cdr_provider_c.xlsx, cell_sites.csv]
skills: [co-location in time windows, site mapping, normalising by activity]
minutes: 35
---
## Task

Someone who carries two phones (one in their own name, one prepaid) leaves a trace: the two phones use the same antenna site at nearly the same time, day after day.

For each of the four prepaid numbers `+31609587624`, `+31609211668`, `+31605829129` and `+31607844159`:

1. Map every event in `calls` to the antenna **site** of its cell (`cell_sites.csv`, `site_id`).
2. An event of the prepaid is *accompanied* by another target if that target has an event at the **same site** within **15 minutes**.
3. Define `pocket`: per prepaid and other target (all targets except the four prepaids), the number of **days** on which at least one accompanied event happened (`days_together`), and that number divided by the number of days the prepaid was active (`share`, rounded to 2 decimals). Keep, per prepaid, the two other targets with the highest share; columns `prepaid`, `other_target`, `days_together`, `share`, sorted by `prepaid`, then `share` from high to low, then `other_target`.

## Setup

```python
from casebook import load_calls

calls = load_calls()
```

## Starter

```python
import pandas as pd

cells = pd.read_csv("data/cell_sites.csv")
PREPAID = ["+31609587624", "+31609211668", "+31605829129", "+31607844159"]

pocket = ...
```

## Solution

```python
import pandas as pd

cells = pd.read_csv("data/cell_sites.csv")
PREPAID = ["+31609587624", "+31609211668", "+31605829129", "+31607844159"]

ev = calls.merge(cells[["cell_id", "site_id"]], on="cell_id", how="left", validate="many_to_one")
ev["day"] = ev["start_local"].dt.strftime("%Y-%m-%d")

pre = ev[ev["target"].isin(PREPAID)][["target", "site_id", "start_local", "day"]]
oth = ev[~ev["target"].isin(PREPAID)][["target", "site_id", "start_local"]]

pairs = pre.merge(oth, on="site_id", suffixes=("", "_o"))
pairs = pairs[(pairs["start_local"] - pairs["start_local_o"]).abs() <= pd.Timedelta("15min")]

active_days = pre.groupby("target")["day"].nunique()
together = (pairs.groupby(["target", "target_o"])["day"].nunique()
                 .reset_index(name="days_together")
                 .rename(columns={"target": "prepaid", "target_o": "other_target"}))
together["share"] = (together["days_together"] / together["prepaid"].map(active_days)).round(2)
pocket = (together.sort_values(["prepaid", "share", "other_target"], ascending=[True, False, True])
                  .groupby("prepaid").head(2).reset_index(drop=True))
print(pocket)
```

## Check

```python
c.frame("pocket", order=True, tol=1e-3)
```

## Wrong: counting events instead of days

```python
import pandas as pd
cells = pd.read_csv("data/cell_sites.csv")
P = ["+31609587624", "+31609211668", "+31605829129", "+31607844159"]
ev = calls.merge(cells[["cell_id", "site_id"]], on="cell_id", how="left")
ev["day"] = ev["start_local"].dt.strftime("%Y-%m-%d")
pre = ev[ev["target"].isin(P)][["target", "site_id", "start_local", "day"]]
oth = ev[~ev["target"].isin(P)][["target", "site_id", "start_local"]]
p = pre.merge(oth, on="site_id", suffixes=("", "_o"))
p = p[(p["start_local"] - p["start_local_o"]).abs() <= pd.Timedelta("15min")]
ad = pre.groupby("target").size()
t = p.groupby(["target", "target_o"]).size().reset_index(name="days_together").rename(columns={"target": "prepaid", "target_o": "other_target"})
t["share"] = (t["days_together"] / t["prepaid"].map(ad)).round(2)
pocket = t.sort_values(["prepaid", "share", "other_target"], ascending=[True, False, True]).groupby("prepaid").head(2).reset_index(drop=True)
```

## Wrong: same cell instead of same site

```python
import pandas as pd
P = ["+31609587624", "+31609211668", "+31605829129", "+31607844159"]
ev = calls.copy()
ev["day"] = ev["start_local"].dt.strftime("%Y-%m-%d")
pre = ev[ev["target"].isin(P)][["target", "cell_id", "start_local", "day"]]
oth = ev[~ev["target"].isin(P)][["target", "cell_id", "start_local"]]
p = pre.merge(oth, on="cell_id", suffixes=("", "_o"))
p = p[(p["start_local"] - p["start_local_o"]).abs() <= pd.Timedelta("15min")]
ad = pre.groupby("target")["day"].nunique()
t = p.groupby(["target", "target_o"])["day"].nunique().reset_index(name="days_together").rename(columns={"target": "prepaid", "target_o": "other_target"})
t["share"] = (t["days_together"] / t["prepaid"].map(ad)).round(2)
pocket = t.sort_values(["prepaid", "share", "other_target"], ascending=[True, False, True]).groupby("prepaid").head(2).reset_index(drop=True)
```

## Hints

1. Merge `calls` with `cell_sites` on `cell_id` to get `site_id`. Cell ids are unique in this file, even across the renumbering in April.
2. Join the prepaid events with the other targets' events on `site_id`, then keep pairs within 15 minutes.
3. Count distinct days per pair, and divide by the number of distinct days on which the prepaid had any event.

## Explanation

Using the site rather than the cell is deliberate: two phones in one pocket are on the same mast, but not necessarily on the same sector or technology, since different providers and phones make different choices. Counting days rather than events keeps one busy afternoon from dominating.

For every prepaid number, the same postpaid number comes first, on two-thirds or more of the prepaid's active days. The runner-up differs per period and is lower, as you would expect from someone who lives or works close by. Co-location makes "same user" plausible, not certain: colleagues who share an office also share a mast. Look at the nights and weekends in particular, when colleagues go home.
