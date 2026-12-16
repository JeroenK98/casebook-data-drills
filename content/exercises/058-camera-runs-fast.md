---
id: 58
title: A camera that runs fast
type: build
lang: python
week: 12
phase: 4
data: [anpr_reads.csv]
skills: [merge_asof, travel times, medians per week, reasoning about clocks]
minutes: 35
---
## New

`pd.Timedelta(minutes=5)` is a duration you can add to or subtract from datetimes. `pd.merge_asof` joins each row to the *nearest earlier* (or later, or nearest) row of another table, instead of an exact match; both tables must be sorted on the time column:

```python
pd.merge_asof(a.sort_values("t"), b.sort_values("t"), on="t",
              direction="nearest", tolerance=pd.Timedelta(minutes=2))
```

`pd.crosstab(rows, columns)` counts combinations, like a pivot table.

## Task

Cameras `CAM06` and `CAM07` stand about a kilometre apart on the same road. Going west, a vehicle passes `CAM07` first and then `CAM06`; going east, the other way round. The travel time between them should be roughly the same every week, but a colleague noticed that some vehicles seem to reach `CAM06` before they left `CAM07`.

1. Pair every read at `CAM06` with the **nearest** read of the same plate at `CAM07` in the same direction (`direction` is `W` or `E`), at most 10 minutes apart. Use `pd.merge_asof`.
2. Travel time: going west `t(CAM06) − t(CAM07)`, going east `t(CAM07) − t(CAM06)`, in seconds.
3. Define `weekly`: one row per ISO week (of the `CAM06` read), with the columns `week`, `median_w`, `median_e` (median travel times), `travel_s = (median_e + median_w) / 2` and `offset_s = (median_e − median_w) / 2`, all rounded to 1 decimal, sorted by `week`.

If one camera's clock is wrong by *x* seconds, the travel time in one direction is *x* too long and in the other *x* too short. The average of the two is the true travel time; half the difference is the clock error.

## Starter

```python
import pandas as pd

reads = pd.read_csv("data/anpr_reads.csv", parse_dates=["timestamp"])

weekly = ...
```

## Solution

```python
import pandas as pd

reads = pd.read_csv("data/anpr_reads.csv", parse_dates=["timestamp"])

parts = []
for direction in ["W", "E"]:
    c6 = reads[(reads["camera_id"] == "CAM06") & (reads["direction"] == direction)][["plate_read", "timestamp"]]
    c7 = reads[(reads["camera_id"] == "CAM07") & (reads["direction"] == direction)][["plate_read", "timestamp"]]
    pair = pd.merge_asof(c6.rename(columns={"timestamp": "t6"}).sort_values("t6"),
                         c7.rename(columns={"timestamp": "t7"}).sort_values("t7"),
                         left_on="t6", right_on="t7", by="plate_read",
                         direction="nearest", tolerance=pd.Timedelta("10min")).dropna(subset=["t7"])
    seconds = (pair["t6"] - pair["t7"]).dt.total_seconds()
    pair["travel"] = seconds if direction == "W" else -seconds
    pair["direction"] = direction
    parts.append(pair)

pairs = pd.concat(parts)
pairs["week"] = pairs["t6"].dt.isocalendar().week.astype(int)
med = pairs.pivot_table(index="week", columns="direction", values="travel", aggfunc="median")

weekly = pd.DataFrame({
    "week": med.index,
    "median_w": med["W"].values,
    "median_e": med["E"].values,
})
weekly["travel_s"] = (weekly["median_e"] + weekly["median_w"]) / 2
weekly["offset_s"] = (weekly["median_e"] - weekly["median_w"]) / 2
weekly = weekly.round(1).reset_index(drop=True)
print(weekly)
```

## Check

```python
c.frame("weekly", tol=1e-3, order=False)
```

## Wrong: one direction only

```python
import pandas as pd
reads = pd.read_csv("data/anpr_reads.csv", parse_dates=["timestamp"])
c6 = reads[reads["camera_id"] == "CAM06"][["plate_read", "timestamp"]].rename(columns={"timestamp": "t6"}).sort_values("t6")
c7 = reads[reads["camera_id"] == "CAM07"][["plate_read", "timestamp"]].rename(columns={"timestamp": "t7"}).sort_values("t7")
p = pd.merge_asof(c6, c7, left_on="t6", right_on="t7", by="plate_read", direction="nearest", tolerance=pd.Timedelta("10min")).dropna()
p["travel"] = (p["t6"] - p["t7"]).dt.total_seconds().abs()
p["week"] = p["t6"].dt.isocalendar().week.astype(int)
m = p.groupby("week")["travel"].median()
weekly = pd.DataFrame({"week": m.index, "median_w": m.values, "median_e": m.values})
weekly["travel_s"] = (weekly["median_e"] + weekly["median_w"]) / 2
weekly["offset_s"] = (weekly["median_e"] - weekly["median_w"]) / 2
weekly = weekly.round(1)
```

## Wrong: mean instead of median

```python
import pandas as pd
reads = pd.read_csv("data/anpr_reads.csv", parse_dates=["timestamp"])
parts = []
for d in ["W", "E"]:
    c6 = reads[(reads["camera_id"] == "CAM06") & (reads["direction"] == d)][["plate_read", "timestamp"]].rename(columns={"timestamp": "t6"}).sort_values("t6")
    c7 = reads[(reads["camera_id"] == "CAM07") & (reads["direction"] == d)][["plate_read", "timestamp"]].rename(columns={"timestamp": "t7"}).sort_values("t7")
    p = pd.merge_asof(c6, c7, left_on="t6", right_on="t7", by="plate_read", direction="nearest", tolerance=pd.Timedelta("10min")).dropna(subset=["t7"])
    s = (p["t6"] - p["t7"]).dt.total_seconds()
    p["travel"] = s if d == "W" else -s
    p["direction"] = d
    parts.append(p)
pp = pd.concat(parts)
pp["week"] = pp["t6"].dt.isocalendar().week.astype(int)
m = pp.pivot_table(index="week", columns="direction", values="travel", aggfunc="mean")
weekly = pd.DataFrame({"week": m.index, "median_w": m["W"].values, "median_e": m["E"].values})
weekly["travel_s"] = (weekly["median_e"] + weekly["median_w"]) / 2
weekly["offset_s"] = (weekly["median_e"] - weekly["median_w"]) / 2
weekly = weekly.round(1)
```

## Hints

1. `pd.merge_asof(left, right, left_on=..., right_on=..., by="plate_read", direction="nearest", tolerance=...)` joins each left row to the nearest right row of the same plate in time. Both frames must be sorted on the time column.
2. Do west and east separately, then combine them with `pd.concat`.
3. `pivot_table(index="week", columns="direction", values="travel", aggfunc="median")` puts both medians side by side.

## Explanation

The travel time going west shrinks every week and becomes negative; going east it grows. The road did not change. One camera's clock is running away. Averaging the two directions cancels the clock error and gives a steady true travel time of a little over two minutes; half the difference shows the error growing by almost a minute a week, to around five minutes by mid-April.

A clock error of five minutes is enough to put a vehicle at the wrong side of an event, or to make two vehicles that drove together look minutes apart. Before you use the times of a camera as evidence, check them against neighbouring cameras, as you did here. Medians are used because a few vehicles stop for fuel or a phone call between the cameras, which would drag a mean upwards.
