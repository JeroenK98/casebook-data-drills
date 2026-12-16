---
id: 54
title: Where did it stop?
type: build
lang: python
week: 11
phase: 4
data: [gps_tracker.csv]
skills: [run-length grouping, cumsum trick, stop detection]
minutes: 35
---
## New

`.cumsum()` adds up a column as it goes: `[1, 0, 1, 1].cumsum()` gives `[1, 1, 2, 3]`. A classic use: mark each row where something *starts* (True = 1), and the running total gives every row the number of the episode it belongs to. Then `groupby` that number.

## Task

Where did tracker `GT-3305` stand still in the night of **7 to 8 May 2026**, from 20:00 to 08:00 Dutch time?

Use the tracker's own `speed_kmh`: a ping is *stationary* if the speed is below 3 km/h. A **stop** is a run of consecutive stationary pings (after removing exact duplicates) that lasts at least 10 minutes, from the first to the last ping of the run.

Define `stops`: one row per stop, with the columns:

- `start_local`, `end_local`: text, `yyyy-mm-dd HH:MM`;
- `minutes`: duration, rounded to 1 decimal;
- `n_pings`;
- `lat`, `lon`: the **median** position of the run, rounded to 4 decimals;

sorted by `start_local`.

## Starter

```python
import pandas as pd

gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"])

stops = ...
```

## Solution

```python
import pandas as pd

gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"])
gps = gps.drop_duplicates()
gps["local"] = gps["timestamp_utc"].dt.tz_localize("UTC").dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None)

t = gps[(gps["device_id"] == "GT-3305")
        & (gps["local"] >= "2026-05-07 20:00") & (gps["local"] < "2026-05-08 08:00")]
t = t.sort_values("local").reset_index(drop=True)

t["still"] = t["speed_kmh"] < 3
# a new run starts whenever 'still' changes value
t["run"] = (t["still"] != t["still"].shift()).cumsum()

runs = (t[t["still"]].groupby("run")
          .agg(start=("local", "min"), end=("local", "max"), n_pings=("local", "size"),
               lat=("lat", "median"), lon=("lon", "median")))
runs["minutes"] = ((runs["end"] - runs["start"]).dt.total_seconds() / 60).round(1)
runs = runs[runs["minutes"] >= 10]

stops = pd.DataFrame({
    "start_local": runs["start"].dt.strftime("%Y-%m-%d %H:%M"),
    "end_local": runs["end"].dt.strftime("%Y-%m-%d %H:%M"),
    "minutes": runs["minutes"],
    "n_pings": runs["n_pings"],
    "lat": runs["lat"].round(4),
    "lon": runs["lon"].round(4),
}).sort_values("start_local").reset_index(drop=True)
print(stops)
```

## Check

```python
c.frame("stops", tol=1e-3, rows_msg="Each uninterrupted run of stationary pings of at least 10 minutes is one stop.")
```

## Wrong: all stationary pings as one group

```python
import pandas as pd
gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"]).drop_duplicates()
gps["local"] = gps["timestamp_utc"].dt.tz_localize("UTC").dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None)
t = gps[(gps["device_id"] == "GT-3305") & (gps["local"] >= "2026-05-07 20:00") & (gps["local"] < "2026-05-08 08:00")].sort_values("local")
s = t[t["speed_kmh"] < 3]
s = s.assign(place=s["lat"].round(3).astype(str) + "," + s["lon"].round(3).astype(str))
r = s.groupby("place").agg(start=("local", "min"), end=("local", "max"), n_pings=("local", "size"), lat=("lat", "median"), lon=("lon", "median"))
r["minutes"] = ((r["end"] - r["start"]).dt.total_seconds() / 60).round(1)
r = r[r["minutes"] >= 10]
stops = pd.DataFrame({"start_local": r["start"].dt.strftime("%Y-%m-%d %H:%M"), "end_local": r["end"].dt.strftime("%Y-%m-%d %H:%M"), "minutes": r["minutes"], "n_pings": r["n_pings"], "lat": r["lat"].round(4), "lon": r["lon"].round(4)}).sort_values("start_local").reset_index(drop=True)
```

## Wrong: window in UTC

```python
import pandas as pd
gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"]).drop_duplicates()
t = gps[(gps["device_id"] == "GT-3305") & (gps["timestamp_utc"] >= "2026-05-07 20:00") & (gps["timestamp_utc"] < "2026-05-08 08:00")].sort_values("timestamp_utc").reset_index(drop=True)
t["local"] = t["timestamp_utc"].dt.tz_localize("UTC").dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None)
t["still"] = t["speed_kmh"] < 3
t["run"] = (t["still"] != t["still"].shift()).cumsum()
r = t[t["still"]].groupby("run").agg(start=("local", "min"), end=("local", "max"), n_pings=("local", "size"), lat=("lat", "median"), lon=("lon", "median"))
r["minutes"] = ((r["end"] - r["start"]).dt.total_seconds() / 60).round(1)
r = r[r["minutes"] >= 10]
stops = pd.DataFrame({"start_local": r["start"].dt.strftime("%Y-%m-%d %H:%M"), "end_local": r["end"].dt.strftime("%Y-%m-%d %H:%M"), "minutes": r["minutes"], "n_pings": r["n_pings"], "lat": r["lat"].round(4), "lon": r["lon"].round(4)}).sort_values("start_local").reset_index(drop=True)
```

## Hints

1. Make a True/False column `still`. A new run starts where it differs from the row before: `t["still"] != t["still"].shift()`.
2. The cumulative sum of that comparison gives every run its own number: `(...).cumsum()`.
3. Group the stationary rows by run number; take first and last time, count and median position. Then keep runs of at least 10 minutes.

## Explanation

The `cumsum` trick turns "consecutive rows with the same value" into groups, and it works for any sequence: stops in a track, streaks of night shifts, series of transactions just under a limit. Learn it by heart.

Grouping by place instead (the first wrong answer) merges two visits to the same spot hours apart into one long "stop", and the times in between become invisible. Order in time is information; keep it.

The median position is robust against a single bad fix within a stop. Compare the positions with the fence of the storage units from "Inside the fence", and with the times in the rental contract of the van.
