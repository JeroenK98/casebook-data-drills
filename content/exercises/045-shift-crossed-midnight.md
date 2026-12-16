---
id: 45
title: The shift that crossed midnight
type: fix
lang: python
week: 9
phase: 3
data: [badge_access.csv]
skills: [pairing events, shift, sessions across midnight]
minutes: 25
---
## New

`.shift(1)` moves a column one row down, so each row can see the previous one; `.diff()` is the difference with the previous row. With `groupby` the shift stays within each group:

```python
reads = reads.sort_values(["plate_read", "timestamp"])
reads["prev"] = reads.groupby("plate_read")["timestamp"].shift(1)
reads["gap"] = reads["timestamp"] - reads["prev"]
```

Always sort first: "previous" means previous in the current row order.

## Task

To compare rosters with reality, a colleague turned the badge swipes at the VCT gate into shifts: per badge and calendar day, the first `VCT-GATE-IN` and the last `VCT-GATE-OUT`. Night shifts came out empty, and the hours worked in March look far too low for some people.

Rewrite it so that each **granted** `VCT-GATE-IN` is paired with the **next** swipe of the same badge at the gate, if that is a `VCT-GATE-OUT` within 16 hours. Define `per_badge` for March 2026 (by the gate-in time) with the columns `badge_id`, `n_shifts` and `hours` (the total, rounded to 2 decimals), sorted by `badge_id`. Gate-ins without a matching gate-out do not count.

## Starter

```python
import pandas as pd

b = pd.read_csv("data/badge_access.csv", parse_dates=["timestamp"])
gate = b[b["reader"].isin(["VCT-GATE-IN", "VCT-GATE-OUT"])].copy()
gate["date"] = gate["timestamp"].dt.date

ins = gate[gate["reader"] == "VCT-GATE-IN"].groupby(["badge_id", "date"])["timestamp"].min()
outs = gate[gate["reader"] == "VCT-GATE-OUT"].groupby(["badge_id", "date"])["timestamp"].max()
days = pd.concat([ins.rename("first_in"), outs.rename("last_out")], axis=1).dropna().reset_index()
days["hours"] = (days["last_out"] - days["first_in"]).dt.total_seconds() / 3600

march = days[days["first_in"].dt.month == 3]
per_badge = (march.groupby("badge_id")
                  .agg(n_shifts=("hours", "size"), hours=("hours", "sum"))
                  .round(2).reset_index())
print(per_badge.head())
```

## Solution

```python
import pandas as pd

b = pd.read_csv("data/badge_access.csv", parse_dates=["timestamp"])
gate = b[b["reader"].isin(["VCT-GATE-IN", "VCT-GATE-OUT"]) & (b["result"] == "granted")]
gate = gate.sort_values(["badge_id", "timestamp"]).copy()

gate["next_reader"] = gate.groupby("badge_id")["reader"].shift(-1)
gate["next_time"] = gate.groupby("badge_id")["timestamp"].shift(-1)

pairs = gate[(gate["reader"] == "VCT-GATE-IN") & (gate["next_reader"] == "VCT-GATE-OUT")].copy()
pairs["hours"] = (pairs["next_time"] - pairs["timestamp"]).dt.total_seconds() / 3600
pairs = pairs[pairs["hours"] <= 16]

march = pairs[(pairs["timestamp"] >= "2026-03-01") & (pairs["timestamp"] < "2026-04-01")]
per_badge = (march.groupby("badge_id")
                  .agg(n_shifts=("hours", "size"), hours=("hours", "sum"))
                  .round(2).reset_index()
                  .sort_values("badge_id"))
print(per_badge.head())
```

## Check

```python
c.frame("per_badge", tol=1e-3, rows_msg="One row per badge with at least one complete shift in March.")
```

## Wrong: denied swipes included

```python
import pandas as pd
b = pd.read_csv("data/badge_access.csv", parse_dates=["timestamp"])
g = b[b["reader"].isin(["VCT-GATE-IN", "VCT-GATE-OUT"])].sort_values(["badge_id", "timestamp"]).copy()
g["nr"] = g.groupby("badge_id")["reader"].shift(-1)
g["nt"] = g.groupby("badge_id")["timestamp"].shift(-1)
p = g[(g["reader"] == "VCT-GATE-IN") & (g["nr"] == "VCT-GATE-OUT")].copy()
p["hours"] = (p["nt"] - p["timestamp"]).dt.total_seconds() / 3600
p = p[(p["hours"] <= 16) & (p["timestamp"] >= "2026-03-01") & (p["timestamp"] < "2026-04-01")]
per_badge = p.groupby("badge_id").agg(n_shifts=("hours", "size"), hours=("hours", "sum")).round(2).reset_index().sort_values("badge_id")
```

## Wrong: not sorted before shifting

```python
import pandas as pd
b = pd.read_csv("data/badge_access.csv", parse_dates=["timestamp"])
g = b[b["reader"].isin(["VCT-GATE-IN", "VCT-GATE-OUT"]) & (b["result"] == "granted")].sort_values("reader").copy()
g["nr"] = g.groupby("badge_id")["reader"].shift(-1)
g["nt"] = g.groupby("badge_id")["timestamp"].shift(-1)
p = g[(g["reader"] == "VCT-GATE-IN") & (g["nr"] == "VCT-GATE-OUT")].copy()
p["hours"] = (p["nt"] - p["timestamp"]).dt.total_seconds() / 3600
p = p[(p["hours"] <= 16) & (p["timestamp"] >= "2026-03-01") & (p["timestamp"] < "2026-04-01")]
per_badge = p.groupby("badge_id").agg(n_shifts=("hours", "size"), hours=("hours", "sum")).round(2).reset_index().sort_values("badge_id")
```

## Hints

1. A night shift starts on one date and ends on the next, so grouping by date can never pair its gate-in with its gate-out.
2. Sort by badge and time, then use `groupby("badge_id")["reader"].shift(-1)` to put the next swipe's reader (and time) on each row.
3. Keep gate-ins whose next swipe is a gate-out, at most 16 hours later. Swipes that were denied did not open the gate.

## Explanation

Grouping by calendar day is the natural first idea, and it is wrong for every shift that crosses midnight. The result is not an error but a quiet bias: night workers seem to work less, and anyone who switched to nights seems to have had days off.

Pairing consecutive events is the robust approach, and `shift` inside a `groupby` is the pandas way to do it. The rules you add (only granted swipes; next swipe must be a gate-out; at most 16 hours) handle the real-world mess: forgotten swipes, tailgating behind a colleague, a denied badge tried twice. Each rule is a decision. In a report, say which rules you used and how many gate-ins remained unpaired.
