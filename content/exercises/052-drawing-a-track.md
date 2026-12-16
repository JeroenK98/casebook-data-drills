---
id: 52
title: Drawing a track
type: build
lang: python
week: 10
phase: 4
data: [gps_tracker.csv, anpr_cameras.csv]
skills: [matplotlib, scatter and line plots, UTC to local]
minutes: 30
---
## New

`for row in df.itertuples():` walks through a table row by row; `row.lat` is that row's value. Useful when each step depends on the previous one. It is slow on large tables, so prefer column operations when they suffice.

## Task

Draw the route of tracker `GT-4471` in the night of **16 to 17 April 2026**, from 21:00 to 06:00 Dutch time, together with the ANPR cameras.

Make a figure with:

- the track as a line (longitude on the x-axis, latitude on the y-axis);
- the pings as small dots, coloured by local time;
- the cameras as markers, each labelled with its `camera_id`;
- a title, and axis labels.

Also define:

- `n_points`: the number of pings in the window;
- `first_local` and `last_local`: the first and last ping time in the window, as text `yyyy-mm-dd HH:MM:SS` in Dutch time;
- `max_lat_point`: the `camera_id` of the camera closest to the most northern ping in the window (use your haversine function).

## Starter

```python
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"])
cams = pd.read_csv("data/anpr_cameras.csv")

n_points = ...
first_local = ...
last_local = ...
max_lat_point = ...
```

## Solution

```python
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"])
cams = pd.read_csv("data/anpr_cameras.csv")


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * np.arcsin(np.sqrt(a))


gps["local"] = gps["timestamp_utc"].dt.tz_localize("UTC").dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None)
t = gps[(gps["device_id"] == "GT-4471")
        & (gps["local"] >= "2026-04-16 21:00") & (gps["local"] < "2026-04-17 06:00")].sort_values("local")

n_points = len(t)
first_local = t["local"].min().strftime("%Y-%m-%d %H:%M:%S")
last_local = t["local"].max().strftime("%Y-%m-%d %H:%M:%S")

north = t.loc[t["lat"].idxmax()]
d = haversine_km(north["lat"], north["lon"], cams["lat"], cams["lon"])
max_lat_point = cams.loc[d.idxmin(), "camera_id"]

fig, ax = plt.subplots(figsize=(8, 7))
ax.plot(t["lon"], t["lat"], color="0.6", linewidth=0.8, zorder=1)
hours = (t["local"] - t["local"].min()).dt.total_seconds() / 3600
pts = ax.scatter(t["lon"], t["lat"], c=hours, s=6, cmap="viridis", zorder=2)
fig.colorbar(pts, ax=ax, label="hours after first ping")
ax.scatter(cams["lon"], cams["lat"], marker="s", s=18, color="black", zorder=3)
for cam in cams.itertuples():
    ax.annotate(cam.camera_id, (cam.lon, cam.lat), fontsize=7, xytext=(3, 3), textcoords="offset points")
ax.set_xlabel("longitude")
ax.set_ylabel("latitude")
ax.set_title("GT-4471, 16 April 21:00 to 17 April 06:00 (local time)")
ax.set_aspect(1 / np.cos(np.radians(52.15)))
plt.show()
print(n_points, first_local, last_local, max_lat_point)
```

## Check

```python
c.value("n_points", msg="The window is in Dutch local time; the tracker records UTC.")
c.value("first_local")
c.value("last_local")
c.value("max_lat_point")
```

## Wrong: window applied to UTC

```python
import numpy as np
import pandas as pd
gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"])
cams = pd.read_csv("data/anpr_cameras.csv")
t = gps[(gps["device_id"] == "GT-4471") & (gps["timestamp_utc"] >= "2026-04-16 21:00") & (gps["timestamp_utc"] < "2026-04-17 06:00")]
n_points = len(t)
first_local = t["timestamp_utc"].min().strftime("%Y-%m-%d %H:%M:%S")
last_local = t["timestamp_utc"].max().strftime("%Y-%m-%d %H:%M:%S")
n = t.loc[t["lat"].idxmax()]
d = np.hypot(cams["lat"] - n["lat"], cams["lon"] - n["lon"])
max_lat_point = cams.loc[d.idxmin(), "camera_id"]
```

## Wrong: the first ping instead of the most northern

```python
import numpy as np
import pandas as pd
gps = pd.read_csv("data/gps_tracker.csv", parse_dates=["timestamp_utc"])
cams = pd.read_csv("data/anpr_cameras.csv")
gps["local"] = gps["timestamp_utc"].dt.tz_localize("UTC").dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None)
t = gps[(gps["device_id"] == "GT-4471") & (gps["local"] >= "2026-04-16 21:00") & (gps["local"] < "2026-04-17 06:00")].sort_values("local")
n_points = len(t)
first_local = t["local"].min().strftime("%Y-%m-%d %H:%M:%S")
last_local = t["local"].max().strftime("%Y-%m-%d %H:%M:%S")
n = t.iloc[0]
d = np.hypot(cams["lat"] - n["lat"], cams["lon"] - n["lon"])
max_lat_point = cams.loc[d.idxmin(), "camera_id"]
```

## Hints

1. Convert to local time first, then select the window. `.dt.tz_localize(None)` afterwards makes comparisons with plain text times easy.
2. `ax.plot(x, y)` draws the line; `ax.scatter(x, y, c=values)` colours dots by a value; `ax.annotate(text, (x, y))` writes a label.
3. One degree of longitude is shorter than one degree of latitude at 52° north. `ax.set_aspect(1 / np.cos(np.radians(52.15)))` keeps the map from looking stretched.

## Explanation

A map is the quickest check on location data: gaps, jumps and impossible routes show up at once, as do stops. Plot before you compute.

Set the aspect ratio. Without it, matplotlib stretches the map to fill the box, and a north-south road looks longer than an east-west one of the same length. Colouring the dots by time shows the direction of travel and where the vehicle waited, which a line alone cannot.

The axes here are plain degrees. For a map with streets you would use a tile service, which needs an internet connection and is not available in this exercise environment. In your own work, a library such as folium does this in a few lines.
