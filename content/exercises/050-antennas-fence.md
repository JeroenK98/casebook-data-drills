---
id: 50
title: Which antennas could see the fence?
type: build
lang: python
week: 10
phase: 4
data: [cell_sites.csv, cell_dump_vct.csv]
skills: [bearing, beam width, angles that wrap around 360]
minutes: 35
---
## Task

A mobile phone connects to one **cell**: a sector of an antenna site that points in one direction (`azimuth`, in degrees from north, clockwise) and covers an angle around it (`beam_width`). On the night of 26 March 2026 something happened near the reefer stack at the north of the terminal, at latitude **52.1810**, longitude **3.0940**. A cell dump (request `VD-0326`) was ordered: all phones that used certain cells that night.

1. Using the cells valid on 2026-03-26, find every cell that could serve that point: within **3 km** of it, and with the point inside the sector, i.e. the direction from the site to the point differs from the azimuth by at most half the beam width.
2. Compare with the cells that occur in the dump `VD-0326`.

Define `could_serve` (sorted list of `cell_id`s), `missing_from_dump` (cells that could serve the point but do not occur in the dump) and `not_needed` (cells in the dump that could not serve it), both sorted lists.

The bearing (direction) from point 1 to point 2, in degrees from north:

```
θ = atan2( sin Δλ · cos φ2 ,  cos φ1 · sin φ2 − sin φ1 · cos φ2 · cos Δλ )
bearing = (degrees(θ) + 360) mod 360
```

## Starter

```python
import numpy as np
import pandas as pd

cells = pd.read_csv("data/cell_sites.csv")
dump = pd.read_csv("data/cell_dump_vct.csv")

P_LAT, P_LON = 52.1810, 3.0940

could_serve = ...
missing_from_dump = ...
not_needed = ...
```

## Solution

```python
import numpy as np
import pandas as pd

cells = pd.read_csv("data/cell_sites.csv")
dump = pd.read_csv("data/cell_dump_vct.csv")

P_LAT, P_LON = 52.1810, 3.0940


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * np.arcsin(np.sqrt(a))


def bearing_deg(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    y = np.sin(lon2 - lon1) * np.cos(lat2)
    x = np.cos(lat1) * np.sin(lat2) - np.sin(lat1) * np.cos(lat2) * np.cos(lon2 - lon1)
    return (np.degrees(np.arctan2(y, x)) + 360) % 360


day = "2026-03-26"
valid = cells[(cells["valid_from"] <= day) & (cells["valid_to"].isna() | (cells["valid_to"] >= day))].copy()
valid["km"] = haversine_km(valid["lat"], valid["lon"], P_LAT, P_LON)
valid["bearing"] = bearing_deg(valid["lat"], valid["lon"], P_LAT, P_LON)
# smallest difference between two directions, between -180 and 180
valid["off_axis"] = (valid["bearing"] - valid["azimuth"] + 180) % 360 - 180

ok = valid[(valid["km"] <= 3) & (valid["off_axis"].abs() <= valid["beam_width"] / 2)]
could_serve = sorted(ok["cell_id"].tolist())

in_dump = set(dump.loc[dump["dump_request"] == "VD-0326", "cell_id"])
missing_from_dump = sorted(set(could_serve) - in_dump)
not_needed = sorted(in_dump - set(could_serve))
print(ok[["cell_id", "site_id", "azimuth", "beam_width", "km", "bearing", "off_axis"]])
print(missing_from_dump, not_needed)
```

## Check

```python
c.collection("could_serve")
c.collection("missing_from_dump")
c.collection("not_needed")
```

## Wrong: angles compared directly

```python
import numpy as np
import pandas as pd
cells = pd.read_csv("data/cell_sites.csv")
dump = pd.read_csv("data/cell_dump_vct.csv")
P_LAT, P_LON = 52.1810, 3.0940
def hav(a1, o1, a2, o2):
    a1, o1, a2, o2 = map(np.radians, (a1, o1, a2, o2))
    a = np.sin((a2 - a1) / 2) ** 2 + np.cos(a1) * np.cos(a2) * np.sin((o2 - o1) / 2) ** 2
    return 2 * 6371.0088 * np.arcsin(np.sqrt(a))
def brg(a1, o1, a2, o2):
    a1, o1, a2, o2 = map(np.radians, (a1, o1, a2, o2))
    return (np.degrees(np.arctan2(np.sin(o2 - o1) * np.cos(a2), np.cos(a1) * np.sin(a2) - np.sin(a1) * np.cos(a2) * np.cos(o2 - o1))) + 360) % 360
v = cells[(cells["valid_from"] <= "2026-03-26") & (cells["valid_to"].isna() | (cells["valid_to"] >= "2026-03-26"))].copy()
v["km"] = hav(v["lat"], v["lon"], P_LAT, P_LON)
v["bearing"] = brg(v["lat"], v["lon"], P_LAT, P_LON)
ok = v[(v["km"] <= 3) & ((v["bearing"] - v["azimuth"]).abs() <= v["beam_width"] / 2)]
could_serve = sorted(ok["cell_id"].tolist())
d = set(dump.loc[dump["dump_request"] == "VD-0326", "cell_id"])
missing_from_dump = sorted(set(could_serve) - d)
not_needed = sorted(d - set(could_serve))
```

## Wrong: bearing from the point to the site

```python
import numpy as np
import pandas as pd
cells = pd.read_csv("data/cell_sites.csv")
dump = pd.read_csv("data/cell_dump_vct.csv")
P_LAT, P_LON = 52.1810, 3.0940
def hav(a1, o1, a2, o2):
    a1, o1, a2, o2 = map(np.radians, (a1, o1, a2, o2))
    a = np.sin((a2 - a1) / 2) ** 2 + np.cos(a1) * np.cos(a2) * np.sin((o2 - o1) / 2) ** 2
    return 2 * 6371.0088 * np.arcsin(np.sqrt(a))
def brg(a1, o1, a2, o2):
    a1, o1, a2, o2 = map(np.radians, (a1, o1, a2, o2))
    return (np.degrees(np.arctan2(np.sin(o2 - o1) * np.cos(a2), np.cos(a1) * np.sin(a2) - np.sin(a1) * np.cos(a2) * np.cos(o2 - o1))) + 360) % 360
v = cells[(cells["valid_from"] <= "2026-03-26") & (cells["valid_to"].isna() | (cells["valid_to"] >= "2026-03-26"))].copy()
v["km"] = hav(v["lat"], v["lon"], P_LAT, P_LON)
v["bearing"] = brg(P_LAT, P_LON, v["lat"], v["lon"])
v["off"] = (v["bearing"] - v["azimuth"] + 180) % 360 - 180
ok = v[(v["km"] <= 3) & (v["off"].abs() <= v["beam_width"] / 2)]
could_serve = sorted(ok["cell_id"].tolist())
d = set(dump.loc[dump["dump_request"] == "VD-0326", "cell_id"])
missing_from_dump = sorted(set(could_serve) - d)
not_needed = sorted(d - set(could_serve))
```

## Hints

1. Filter the cells on their validity first: some sites were renumbered in April.
2. The bearing you need is from the **site** to the point, because that is the direction the antenna would have to point.
3. A direction of 10° and an azimuth of 349° are 21° apart, not 339°. `(bearing - azimuth + 180) % 360 - 180` gives the difference between −180 and 180.

## Explanation

Compass directions wrap around: 359° and 1° are neighbours. Subtracting them directly gives 358°, and every sector that points roughly north is quietly excluded. In this case that is every cell that matters, so the naive version finds nothing at all.

The comparison with the dump shows something that happens in practice: requests are often made for all cells of the nearest sites, by habit or for speed. That includes sectors pointing away from the location, which bring in many irrelevant phones, and it can miss a cell of the right site on another technology. A cell dump is only as good as the choice of cells, so check the choice before you start analysing the result.

A sector and a radius are a model. Real coverage depends on terrain, buildings, load and the technology; a phone sometimes uses a cell far away. Treat "could serve" as "plausible", and the result as an indication of area, never of a position.
