---
id: 55
title: Silence on the line
type: build
lang: python
week: 11
phase: 4
data: [gps_tracker.csv]
skills: [gaps between events, classification, data completeness]
minutes: 25
---
## Task

A tracker that says nothing for hours does not mean that the vehicle did nothing. Before you draw conclusions from a track, find where it is silent, and why.

After removing exact duplicates, find every **gap of more than 60 minutes** between two consecutive pings of the same device. Define `gaps` with the columns:

- `device_id`;
- `from_local`, `to_local`: the pings before and after the gap, text `yyyy-mm-dd HH:MM`, Dutch time;
- `hours`: rounded to 1 decimal;
- `battery_before`: the battery percentage of the ping before the gap;
- `reason`: `battery` if `battery_before` is at most 1, `battery replaced` if the battery is back at 95 or more after the gap but not because it was empty (in other words: `battery_before` above 1, battery after the gap at least 95), otherwise `no fix`;

sorted by `device_id` and `from_local`. Then define `summary`: the number of gaps and total hours per `reason` (columns `reason`, `n_gaps`, `hours`, hours rounded to 1), sorted by `reason`.

## Starter

```python
import pandas as pd

gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"])

gaps = ...
summary = ...
```

## Solution

```python
import numpy as np
import pandas as pd

gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"])
g = gps.drop_duplicates().sort_values(["device_id", "timestamp_utc"]).reset_index(drop=True)
g["local"] = g["timestamp_utc"].dt.tz_localize("UTC").dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None)

g["next_local"] = g.groupby("device_id")["local"].shift(-1)
g["next_utc"] = g.groupby("device_id")["timestamp_utc"].shift(-1)
g["battery_after"] = g.groupby("device_id")["battery_pct"].shift(-1)
g["hours"] = (g["next_utc"] - g["timestamp_utc"]).dt.total_seconds() / 3600

big = g[g["hours"] > 1].copy()
big["reason"] = np.select(
    [big["battery_pct"] <= 1, big["battery_after"] >= 95],
    ["battery", "battery replaced"],
    default="no fix",
)
gaps = pd.DataFrame({
    "device_id": big["device_id"],
    "from_local": big["local"].dt.strftime("%Y-%m-%d %H:%M"),
    "to_local": big["next_local"].dt.strftime("%Y-%m-%d %H:%M"),
    "hours": big["hours"].round(1),
    "battery_before": big["battery_pct"],
    "reason": big["reason"],
}).sort_values(["device_id", "from_local"]).reset_index(drop=True)

summary = (gaps.groupby("reason").agg(n_gaps=("hours", "size"), hours=("hours", "sum"))
               .round(1).reset_index())
print(gaps)
print(summary)
```

## Check

```python
c.frame("gaps", tol=1e-3, rows_msg="A gap is more than 60 minutes between two consecutive pings of the same device.")
c.frame("summary", tol=1e-3)
```

## Wrong: battery replacements not recognised

```python
import numpy as np
import pandas as pd
gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"])
g = gps.drop_duplicates().sort_values(["device_id", "timestamp_utc"]).reset_index(drop=True)
g["local"] = g["timestamp_utc"].dt.tz_localize("UTC").dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None)
g["next_local"] = g.groupby("device_id")["local"].shift(-1)
g["next_utc"] = g.groupby("device_id")["timestamp_utc"].shift(-1)
g["hours"] = (g["next_utc"] - g["timestamp_utc"]).dt.total_seconds() / 3600
b = g[g["hours"] > 1].copy()
b["reason"] = np.where(b["battery_pct"] <= 1, "battery", "no fix")
gaps = pd.DataFrame({"device_id": b["device_id"], "from_local": b["local"].dt.strftime("%Y-%m-%d %H:%M"), "to_local": b["next_local"].dt.strftime("%Y-%m-%d %H:%M"), "hours": b["hours"].round(1), "battery_before": b["battery_pct"], "reason": b["reason"]}).sort_values(["device_id", "from_local"]).reset_index(drop=True)
summary = gaps.groupby("reason").agg(n_gaps=("hours", "size"), hours=("hours", "sum")).round(1).reset_index()
```

## Wrong: conditions in the wrong order

```python
import numpy as np
import pandas as pd
gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"])
g = gps.drop_duplicates().sort_values(["device_id", "timestamp_utc"]).reset_index(drop=True)
g["local"] = g["timestamp_utc"].dt.tz_localize("UTC").dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None)
g["next_local"] = g.groupby("device_id")["local"].shift(-1)
g["next_utc"] = g.groupby("device_id")["timestamp_utc"].shift(-1)
g["battery_after"] = g.groupby("device_id")["battery_pct"].shift(-1)
g["hours"] = (g["next_utc"] - g["timestamp_utc"]).dt.total_seconds() / 3600
b = g[g["hours"] > 1].copy()
b["reason"] = np.select([b["battery_after"] >= 95, b["battery_pct"] <= 1], ["battery replaced", "battery"], default="no fix")
gaps = pd.DataFrame({"device_id": b["device_id"], "from_local": b["local"].dt.strftime("%Y-%m-%d %H:%M"), "to_local": b["next_local"].dt.strftime("%Y-%m-%d %H:%M"), "hours": b["hours"].round(1), "battery_before": b["battery_pct"], "reason": b["reason"]}).sort_values(["device_id", "from_local"]).reset_index(drop=True)
summary = gaps.groupby("reason").agg(n_gaps=("hours", "size"), hours=("hours", "sum")).round(1).reset_index()
```

## Hints

1. Put the next ping's time and battery on each row with `groupby("device_id")[...].shift(-1)`.
2. Measure the gap in UTC, so that a clock change can never add or remove an hour. Show the times in local time.
3. `np.select([cond1, cond2], [label1, label2], default=label3)` checks the conditions in order, like `CASE` in SQL.

## Explanation

Gaps have causes, and the causes matter for what you can say. An empty battery means the tracker was blind until someone came to replace it; a battery that is suddenly full again means **someone had access to the vehicle**, which is itself a fact worth noting. A gap without a fix at all is typical of an underground car park: the vehicle was probably standing still in a covered place.

When you present a track, present its gaps with it. "The vehicle did not go to the port that night" is only true if the tracker was working that night.
