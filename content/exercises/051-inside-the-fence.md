---
id: 51
title: Inside the fence
type: build
lang: python
week: 10
phase: 4
data: [gps_tracker.csv]
skills: [point in polygon, geofencing, UTC to local]
minutes: 25
---
## New

**Plotting** with matplotlib:

```python
import matplotlib.pyplot as plt
fig, ax = plt.subplots()
ax.scatter(cams["lon"], cams["lat"], s=10)
ax.set_aspect(1 / 0.62)    # at 52 degrees north, a degree of longitude is about 0.62 of one of latitude
plt.show()
```

A picture of the points is the fastest check that coordinates are not swapped or shifted.

## Task

A *geofence* is an area drawn on a map: the question is which positions fall inside it. The storage units on Kompasstraat in De Slikken are enclosed by this fence (corners as latitude, longitude, in order):

```
(52.2227, 3.1494)  (52.2228, 3.1517)  (52.2213, 3.1519)  (52.2211, 3.1496)
```

Using the tracker data (times are **UTC**), define `visits`: one row per tracker and **local** calendar day on which it was inside the fence, with the columns `device_id`, `day` (text, `yyyy-mm-dd`, Dutch local time), `n_pings`, `first_local` and `last_local` (text, `HH:MM`), sorted by `device_id` and `day`.

You may use `matplotlib.path.Path(...).contains_points(...)`, which is available in the browser.

## Starter

```python
import pandas as pd
from matplotlib.path import Path

gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"])

FENCE = [(52.2227, 3.1494), (52.2228, 3.1517), (52.2213, 3.1519), (52.2211, 3.1496)]

visits = ...
```

## Solution

```python
import pandas as pd
from matplotlib.path import Path

gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"])

FENCE = [(52.2227, 3.1494), (52.2228, 3.1517), (52.2213, 3.1519), (52.2211, 3.1496)]

fence = Path(FENCE)
gps["inside"] = fence.contains_points(gps[["lat", "lon"]].to_numpy())
gps["local"] = gps["timestamp_utc"].dt.tz_localize("UTC").dt.tz_convert("Europe/Amsterdam")

ins = gps[gps["inside"]].copy()
ins["day"] = ins["local"].dt.strftime("%Y-%m-%d")
visits = (ins.groupby(["device_id", "day"])
             .agg(n_pings=("local", "size"), first_local=("local", "min"), last_local=("local", "max"))
             .reset_index())
visits["first_local"] = visits["first_local"].dt.strftime("%H:%M")
visits["last_local"] = visits["last_local"].dt.strftime("%H:%M")
print(visits)
```

## Check

```python
c.frame("visits", cols=["device_id", "day", "n_pings", "first_local", "last_local"])
```

## Wrong: times left in UTC

```python
import pandas as pd
from matplotlib.path import Path
gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"])
gps["inside"] = Path([(52.2227, 3.1494), (52.2228, 3.1517), (52.2213, 3.1519), (52.2211, 3.1496)]).contains_points(gps[["lat", "lon"]].to_numpy())
ins = gps[gps["inside"]].copy()
ins["day"] = ins["timestamp_utc"].dt.strftime("%Y-%m-%d")
visits = ins.groupby(["device_id", "day"]).agg(n_pings=("timestamp_utc", "size"), first_local=("timestamp_utc", "min"), last_local=("timestamp_utc", "max")).reset_index()
visits["first_local"] = visits["first_local"].dt.strftime("%H:%M")
visits["last_local"] = visits["last_local"].dt.strftime("%H:%M")
```

## Wrong: longitude and latitude swapped

```python
import pandas as pd
from matplotlib.path import Path
gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"])
gps["inside"] = Path([(52.2227, 3.1494), (52.2228, 3.1517), (52.2213, 3.1519), (52.2211, 3.1496)]).contains_points(gps[["lon", "lat"]].to_numpy())
gps["local"] = gps["timestamp_utc"].dt.tz_localize("UTC").dt.tz_convert("Europe/Amsterdam")
ins = gps[gps["inside"]].copy()
ins["day"] = ins["local"].dt.strftime("%Y-%m-%d")
visits = ins.groupby(["device_id", "day"]).agg(n_pings=("local", "size"), first_local=("local", "min"), last_local=("local", "max")).reset_index()
visits["first_local"] = visits["first_local"].dt.strftime("%H:%M")
visits["last_local"] = visits["last_local"].dt.strftime("%H:%M")
```

## Hints

1. `Path(FENCE).contains_points(points)` takes an array of `(lat, lon)` pairs in the **same order** as the fence corners, and returns True/False for each.
2. The tracker times are UTC: `dt.tz_localize("UTC").dt.tz_convert("Europe/Amsterdam")`.
3. Group by device and local day; take the count, the minimum and the maximum of the local time.

## Explanation

Point-in-polygon is the basic operation of geofencing. The method behind `contains_points` is simple: draw a line from the point in one direction and count how often it crosses the edge of the polygon. An odd number means inside.

Two details decide whether the result is right. The coordinate order must be the same for the fence and the points (`lat, lon` here; many mapping tools use `lon, lat`), and with the order swapped nothing is inside at all. And times must be local before you call something "the night of 7 May": in UTC, a visit at 01:30 in May is still on the previous day.

A GPS fix has an error of several metres, more near buildings. For a fence this small, a visit at the edge may be a neighbour's yard. Count pings, look at the times, and use the result as a lead.
