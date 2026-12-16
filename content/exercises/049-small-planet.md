---
id: 49
title: A very small planet
type: fix
lang: python
week: 10
phase: 4
data: [anpr_cameras.csv]
skills: [radians, sanity checks]
minutes: 15
---
## Task

A colleague computed the straight-line distance from the terminal gate camera `CAM01` to every other camera. The numbers look plausible at first sight: a few kilometres here and there. They are wrong.

Fix the script so that `from_gate` (columns `camera_id` and `km`, rounded to 3 decimals, sorted by `km`, without `CAM01` itself) is right.

## Starter

```python
import numpy as np
import pandas as pd

cams = pd.read_csv("data/anpr_cameras.csv")


def haversine_km(lat1, lon1, lat2, lon2):
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * np.arcsin(np.sqrt(a))


gate = cams[cams["camera_id"] == "CAM01"].iloc[0]
others = cams[cams["camera_id"] != "CAM01"].copy()
others["km"] = haversine_km(gate["lat"], gate["lon"], others["lat"], others["lon"]).round(3)
from_gate = others[["camera_id", "km"]].sort_values("km")
print(from_gate.head())
```

## Solution

```python
import numpy as np
import pandas as pd

cams = pd.read_csv("data/anpr_cameras.csv")


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * np.arcsin(np.sqrt(a))


# sanity check: one degree of latitude is about 111 km
print(haversine_km(52.0, 3.0, 53.0, 3.0))

gate = cams[cams["camera_id"] == "CAM01"].iloc[0]
others = cams[cams["camera_id"] != "CAM01"].copy()
others["km"] = haversine_km(gate["lat"], gate["lon"], others["lat"], others["lon"]).round(3)
from_gate = others[["camera_id", "km"]].sort_values("km")
print(from_gate.head())
```

## Check

```python
c.frame("from_gate", tol=1e-3, order=False)
```

## Wrong: the earth's radius in metres

```python
import numpy as np
import pandas as pd
cams = pd.read_csv("data/anpr_cameras.csv")
def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371008.8 * np.arcsin(np.sqrt(a))
gate = cams[cams["camera_id"] == "CAM01"].iloc[0]
others = cams[cams["camera_id"] != "CAM01"].copy()
others["km"] = haversine_km(gate["lat"], gate["lon"], others["lat"], others["lon"]).round(3)
from_gate = others[["camera_id", "km"]].sort_values("km")
```

## Hints

1. Test the function on a case you know: one degree of latitude is about 111 km.
2. What unit do `np.sin` and `np.cos` expect?
3. Convert all four coordinates with `np.radians` before using them.

## Explanation

Trigonometric functions work in radians. Fed with degrees, `np.sin` still returns a number, only the wrong one, and here the result happens to be in a plausible range, because the differences between the coordinates are small. That is the dangerous kind of bug: no error, and output that looks reasonable.

The cure is a test with a known answer. One degree of latitude is 111 km anywhere on earth, and one degree of longitude at 52° north is about 68.5 km. A line like `print(haversine_km(52, 3, 53, 3))` costs nothing and catches the bug at once.
