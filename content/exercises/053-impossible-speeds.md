---
id: 53
title: Impossible speeds
type: build
lang: python
week: 11
phase: 4
data: [gps_tracker.csv]
skills: [duplicates, diff and shift per group, speed between points, outliers]
minutes: 30
---
## Task

GPS trackers make mistakes: a message is sent twice, or a reflection off a building puts a position kilometres away for one ping. Before you use a track, clean it.

1. Remove exact duplicate rows. Define `n_duplicates`: how many rows you removed.
2. For each ping, compute the speed **into** the ping (from the previous ping of the same device) and **out of** it (to the next ping), in km/h, from distance and time.
3. A ping is a *spike* if both speeds are above 200 km/h: the tracker jumped away and came straight back. Define `spikes`: a DataFrame with `device_id` and `n_spikes`, sorted by `device_id`, and `clean`: the de-duplicated data without the spikes, sorted by `device_id` and `timestamp_utc`, with the original columns only.

## Starter

```python
import numpy as np
import pandas as pd

gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"])


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * np.arcsin(np.sqrt(a))


n_duplicates = ...
spikes = ...
clean = ...
```

## Solution

```python
import numpy as np
import pandas as pd

gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"])


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * np.arcsin(np.sqrt(a))


n_duplicates = int(gps.duplicated().sum())
g = gps.drop_duplicates().sort_values(["device_id", "timestamp_utc"]).reset_index(drop=True)

prev = g.groupby("device_id")[["timestamp_utc", "lat", "lon"]].shift(1)
nxt = g.groupby("device_id")[["timestamp_utc", "lat", "lon"]].shift(-1)

hours_in = (g["timestamp_utc"] - prev["timestamp_utc"]).dt.total_seconds() / 3600
hours_out = (nxt["timestamp_utc"] - g["timestamp_utc"]).dt.total_seconds() / 3600
speed_in = haversine_km(prev["lat"], prev["lon"], g["lat"], g["lon"]) / hours_in
speed_out = haversine_km(g["lat"], g["lon"], nxt["lat"], nxt["lon"]) / hours_out

is_spike = (speed_in > 200) & (speed_out > 200)
spikes = g[is_spike].groupby("device_id").size().reset_index(name="n_spikes")
clean = g[~is_spike][gps.columns].reset_index(drop=True)
print(n_duplicates)
print(spikes)
print(len(gps), len(clean))
```

## Check

```python
c.value("n_duplicates")
c.frame("spikes", rows_msg="One row per device.")
c.frame("clean", cols=["device_id", "timestamp_utc", "lat", "lon", "speed_kmh", "battery_pct"],
        rows_msg="Remove the duplicates first, then the spikes.")
```

## Wrong: duplicates left in

```python
import numpy as np
import pandas as pd
gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"])
def hav(a1, o1, a2, o2):
    a1, o1, a2, o2 = map(np.radians, (a1, o1, a2, o2))
    a = np.sin((a2 - a1) / 2) ** 2 + np.cos(a1) * np.cos(a2) * np.sin((o2 - o1) / 2) ** 2
    return 2 * 6371.0088 * np.arcsin(np.sqrt(a))
n_duplicates = int(gps.duplicated().sum())
g = gps.sort_values(["device_id", "timestamp_utc"]).reset_index(drop=True)
p = g.groupby("device_id")[["timestamp_utc", "lat", "lon"]].shift(1)
n = g.groupby("device_id")[["timestamp_utc", "lat", "lon"]].shift(-1)
vi = hav(p["lat"], p["lon"], g["lat"], g["lon"]) / ((g["timestamp_utc"] - p["timestamp_utc"]).dt.total_seconds() / 3600)
vo = hav(g["lat"], g["lon"], n["lat"], n["lon"]) / ((n["timestamp_utc"] - g["timestamp_utc"]).dt.total_seconds() / 3600)
s = (vi > 200) & (vo > 200)
spikes = g[s].groupby("device_id").size().reset_index(name="n_spikes")
clean = g[~s][gps.columns].reset_index(drop=True)
```

## Wrong: one speed is enough

```python
import numpy as np
import pandas as pd
gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"])
def hav(a1, o1, a2, o2):
    a1, o1, a2, o2 = map(np.radians, (a1, o1, a2, o2))
    a = np.sin((a2 - a1) / 2) ** 2 + np.cos(a1) * np.cos(a2) * np.sin((o2 - o1) / 2) ** 2
    return 2 * 6371.0088 * np.arcsin(np.sqrt(a))
n_duplicates = int(gps.duplicated().sum())
g = gps.drop_duplicates().sort_values(["device_id", "timestamp_utc"]).reset_index(drop=True)
p = g.groupby("device_id")[["timestamp_utc", "lat", "lon"]].shift(1)
vi = hav(p["lat"], p["lon"], g["lat"], g["lon"]) / ((g["timestamp_utc"] - p["timestamp_utc"]).dt.total_seconds() / 3600)
s = vi > 200
spikes = g[s].groupby("device_id").size().reset_index(name="n_spikes")
clean = g[~s][gps.columns].reset_index(drop=True)
```

## Hints

1. Sort by device and time after removing duplicates. `groupby("device_id")[cols].shift(1)` gives the previous ping of the same device; `shift(-1)` the next.
2. Speed = distance (km) / time (hours). With a duplicate, the time is 0 and the speed infinite.
3. A spike goes out and comes back, so both speeds are high. A real fast drive would have one high speed followed by more high speeds.

## Explanation

Removing duplicates first is not a detail. A duplicate has zero time to its twin, so any division by time gives infinity, and both copies, perfectly normal positions, are flagged.

Requiring *both* speeds to be impossible is what separates a spike from the ping after it. With one speed only, the first good position after a spike is thrown away too, because the speed *into* it is also impossible.

The threshold of 200 km/h is a choice: well above any speed a van reaches on these roads, low enough to catch a jump of a few kilometres in 30 seconds. A parked tracker that pings every 15 minutes can jump without reaching 200 km/h, so a few spikes remain. In a report, state the rule and the number of points removed.
