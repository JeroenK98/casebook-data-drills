---
id: 54
title: A tracker in the wrong place
type: build
lang: python
week: 11
phase: 4
data: [gps_tracker.csv, tracker_installations.csv, vehicle_rentals.csv]
skills: [interval checks, merges with conditions, verifying a log]
minutes: 30
---
## Task

The installation log says on which vehicle each tracker was placed, and when it was installed and removed (local time). Analyses assume the log is right. Check it.

1. Define `outside`: per device, the pings (after removing exact duplicates) whose local time is **before installation or after removal**, with the columns `device_id`, `n_pings`, `first_local` and `last_local` (text, `yyyy-mm-dd HH:MM`). Only devices with at least one such ping, sorted by `device_id`.
2. For every device in `outside`, find the rental contracts during which the vehicle was out for the **whole** period from `first_local` to `last_local`. Define `candidates`: columns `device_id`, `contract_no`, `plate`, `out` and `returned` (as in the rentals file), sorted by `device_id` and `contract_no`.

## Starter

```python
import pandas as pd

gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"])
log = pd.read_csv("data/tracker_installations.csv", parse_dates=["installed", "removed"])
rent = pd.read_csv("data/vehicle_rentals.csv", dtype=str)
print(log)

outside = ...
candidates = ...
```

## Solution

```python
import pandas as pd

gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"]).drop_duplicates()
log = pd.read_csv("data/tracker_installations.csv", parse_dates=["installed", "removed"])
rent = pd.read_csv("data/vehicle_rentals.csv", dtype=str)

gps["local"] = gps["timestamp_utc"].dt.tz_localize("UTC").dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None)
m = gps.merge(log[["device_id", "installed", "removed"]], on="device_id", how="left", validate="many_to_one")
off = m[(m["local"] < m["installed"]) | (m["local"] > m["removed"])]

per = off.groupby("device_id")["local"].agg(n_pings="size", first="min", last="max").reset_index()
outside = per.assign(first_local=per["first"].dt.strftime("%Y-%m-%d %H:%M"),
                     last_local=per["last"].dt.strftime("%Y-%m-%d %H:%M"))[
    ["device_id", "n_pings", "first_local", "last_local"]].sort_values("device_id")

r = rent.assign(out_t=pd.to_datetime(rent["out"]), back_t=pd.to_datetime(rent["returned"]))
cand = per.merge(r, how="cross")
cand = cand[(cand["out_t"] <= cand["first"]) & (cand["back_t"] >= cand["last"])]
candidates = cand[["device_id", "contract_no", "plate", "out", "returned"]].sort_values(["device_id", "contract_no"])
print(outside)
print(candidates)
```

## Check

```python
c.frame("outside")
c.frame("candidates", rows_msg="The rental must cover the whole period, from the first to the last ping outside the log.")
```

## Wrong: compared in UTC

```python
import pandas as pd
gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"]).drop_duplicates()
log = pd.read_csv("data/tracker_installations.csv", parse_dates=["installed", "removed"])
rent = pd.read_csv("data/vehicle_rentals.csv", dtype=str)
m = gps.merge(log, on="device_id")
off = m[(m["timestamp_utc"] < m["installed"]) | (m["timestamp_utc"] > m["removed"])]
per = off.groupby("device_id")["timestamp_utc"].agg(n_pings="size", first="min", last="max").reset_index()
outside = per.assign(first_local=per["first"].dt.strftime("%Y-%m-%d %H:%M"), last_local=per["last"].dt.strftime("%Y-%m-%d %H:%M"))[["device_id", "n_pings", "first_local", "last_local"]]
r = rent.assign(o=pd.to_datetime(rent["out"]), b=pd.to_datetime(rent["returned"]))
cc = per.merge(r, how="cross")
candidates = cc[(cc["o"] <= cc["first"]) & (cc["b"] >= cc["last"])][["device_id", "contract_no", "plate", "out", "returned"]]
```

## Wrong: any overlap is enough

```python
import pandas as pd
gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"]).drop_duplicates()
log = pd.read_csv("data/tracker_installations.csv", parse_dates=["installed", "removed"])
rent = pd.read_csv("data/vehicle_rentals.csv", dtype=str)
gps["local"] = gps["timestamp_utc"].dt.tz_localize("UTC").dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None)
m = gps.merge(log, on="device_id")
off = m[(m["local"] < m["installed"]) | (m["local"] > m["removed"])]
per = off.groupby("device_id")["local"].agg(n_pings="size", first="min", last="max").reset_index()
outside = per.assign(first_local=per["first"].dt.strftime("%Y-%m-%d %H:%M"), last_local=per["last"].dt.strftime("%Y-%m-%d %H:%M"))[["device_id", "n_pings", "first_local", "last_local"]]
r = rent.assign(o=pd.to_datetime(rent["out"]), b=pd.to_datetime(rent["returned"]))
cc = per.merge(r, how="cross")
candidates = cc[(cc["o"] <= cc["last"]) & (cc["b"] >= cc["first"])][["device_id", "contract_no", "plate", "out", "returned"]].sort_values(["device_id", "contract_no"])
```

## Hints

1. The log is in local time, the tracker in UTC. Convert the tracker times before comparing.
2. Merge the log onto the pings by `device_id`, then filter: before `installed` **or** after `removed`.
3. For the rentals, a cross join of the outside periods with all contracts, filtered on `out <= first` and `returned >= last`.

## Explanation

The log says that tracker GT-3305 was removed on 22 April because the subject was no longer of interest. Yet it reports positions on 7 and 8 May. Either the log is wrong, or the tracker was moved without the move being recorded. Analyses that trust the log would attribute those positions to the old vehicle, or ignore them.

The rental contracts narrow it down to one van, out for exactly that period. The positions of 7 and 8 May are therefore not "noise after removal" but probably the track of that van, which makes them evidence, and makes the gap in the log something to raise with whoever keeps it.

Overlap is not enough as a test: a contract that covers only part of the period cannot explain all the pings. "Covers the whole period" is the stricter and correct test.
