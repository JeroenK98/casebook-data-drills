---
id: 48
title: How far is it?
type: build
lang: python
week: 10
phase: 4
data: [anpr_cameras.csv]
skills: [haversine formula, numpy, vectorised calculation]
minutes: 30
---
## New

**numpy** (`import numpy as np`) does arithmetic on whole columns: `np.radians`, `np.sin`, `np.cos`, `np.sqrt`, `np.arcsin`. These work on a single number and on a whole column alike, which is what makes a distance formula fast on a million rows. See the reference note on spatial data.

## Task

Phase IV is about place and time. The first tool you need is the distance between two points on the earth.

For two points given as latitude and longitude in **degrees**, the *haversine* formula gives the distance along the earth's surface:

```
φ1, λ1, φ2, λ2 = the four coordinates, converted to radians
a = sin²((φ2 − φ1) / 2) + cos φ1 · cos φ2 · sin²((λ2 − λ1) / 2)
d = 2 · R · arcsin(√a)          with R = 6371.0088 km
```

1. Write `haversine_km(lat1, lon1, lat2, lon2)` with numpy, so that it works for single numbers **and** for whole columns at once.
2. Define `nearest`: for every ANPR camera, the nearest **other** camera, as a DataFrame with the columns `camera_id`, `nearest_id` and `km` (rounded to 3 decimals), sorted by `camera_id`.
3. Define `gate_to_slikken`: the straight-line distance in km between `CAM01` (the terminal gate) and `CAM05` (Slikkenweg south).

## Starter

```python
import numpy as np
import pandas as pd

cams = pd.read_csv("data/anpr_cameras.csv")
print(cams.head())


def haversine_km(lat1, lon1, lat2, lon2):
    ...


nearest = ...
gate_to_slikken = ...
```

## Solution

```python
import numpy as np
import pandas as pd

cams = pd.read_csv("data/anpr_cameras.csv")

R_KM = 6371.0088


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * R_KM * np.arcsin(np.sqrt(a))


# every pair of cameras: a cross join
pairs = cams.merge(cams, how="cross", suffixes=("", "_other"))
pairs = pairs[pairs["camera_id"] != pairs["camera_id_other"]].copy()
pairs["km"] = haversine_km(pairs["lat"], pairs["lon"], pairs["lat_other"], pairs["lon_other"])

nearest = (pairs.sort_values(["camera_id", "km"])
                .drop_duplicates("camera_id")
                .rename(columns={"camera_id_other": "nearest_id"})[["camera_id", "nearest_id", "km"]])
nearest["km"] = nearest["km"].round(3)

c1 = cams.set_index("camera_id").loc["CAM01"]
c5 = cams.set_index("camera_id").loc["CAM05"]
gate_to_slikken = float(haversine_km(c1["lat"], c1["lon"], c5["lat"], c5["lon"]))
print(nearest.head())
print(round(gate_to_slikken, 2))
```

## Check

```python
c.has("haversine_km", "callable")
f = U["haversine_km"]
try:
    one = float(f(52.0, 3.0, 52.0, 4.0))
except Exception as e:
    one = None
c.ok(one is not None and abs(one - 68.47) < 0.1, "One degree of longitude at 52° north is about 68.5 km.",
     f"haversine_km(52, 3, 52, 4) gives {one!r}; expected about 68.47 km.", "value")
try:
    import numpy as _np
    many = f(_np.array([52.0, 52.0]), _np.array([3.0, 3.0]), _np.array([53.0, 52.0]), _np.array([3.0, 3.0]))
    ok = len(many) == 2 and abs(float(many[0]) - 111.19) < 0.1 and abs(float(many[1])) < 1e-9
except Exception:
    ok = False
c.ok(ok, "The function works on whole arrays.", "The function should work on arrays as well as single numbers (use numpy functions, not `math`).", "value")
c.frame("nearest", tol=1e-3)
c.value("gate_to_slikken", tol=1e-3)
```

## Wrong: the math module

```python
import math
import pandas as pd
cams = pd.read_csv("data/anpr_cameras.csv")
def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(math.radians, (lat1, lon1, lat2, lon2))
    a = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(a))
rows = []
for _, a in cams.iterrows():
    best = min((haversine_km(a.lat, a.lon, b.lat, b.lon), b.camera_id) for _, b in cams.iterrows() if b.camera_id != a.camera_id)
    rows.append((a.camera_id, best[1], round(best[0], 3)))
nearest = pd.DataFrame(rows, columns=["camera_id", "nearest_id", "km"])
s = cams.set_index("camera_id")
gate_to_slikken = haversine_km(s.loc["CAM01", "lat"], s.loc["CAM01", "lon"], s.loc["CAM05", "lat"], s.loc["CAM05", "lon"])
```

## Wrong: itself as nearest

```python
import numpy as np
import pandas as pd
cams = pd.read_csv("data/anpr_cameras.csv")
def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * np.arcsin(np.sqrt(a))
p = cams.merge(cams, how="cross", suffixes=("", "_other"))
p["km"] = haversine_km(p["lat"], p["lon"], p["lat_other"], p["lon_other"])
nearest = p.sort_values(["camera_id", "km"]).drop_duplicates("camera_id").rename(columns={"camera_id_other": "nearest_id"})[["camera_id", "nearest_id", "km"]]
nearest["km"] = nearest["km"].round(3)
s = cams.set_index("camera_id")
gate_to_slikken = float(haversine_km(s.loc["CAM01", "lat"], s.loc["CAM01", "lon"], s.loc["CAM05", "lat"], s.loc["CAM05", "lon"]))
```

## Hints

1. Use `np.radians`, `np.sin`, `np.cos`, `np.arcsin` and `np.sqrt`: they work on numbers and on whole columns.
2. `cams.merge(cams, how="cross", suffixes=("", "_other"))` gives every pair of cameras, including each camera with itself.
3. Sort the pairs by camera and distance, and keep the first row per camera.

## Explanation

Writing the formula with numpy instead of `math` makes it **vectorised**: one call computes thousands of distances at once, which matters as soon as you compare every GPS point with every camera.

The cross join is the simplest way to compare everything with everything. It grows fast (35 cameras give 1,225 pairs; 10,000 GPS points against 35 cameras give 350,000), so for bigger sets you first narrow the candidates, for instance with a bounding box.

Straight-line distance is a lower bound for distance by road. Over a few kilometres in a port with water and bridges, the road can be twice as long. When you calculate whether a journey was possible in a given time, say which of the two you used.
