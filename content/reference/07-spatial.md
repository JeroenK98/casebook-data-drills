---
title: Distances, antennas and areas
topic: spatial
---
**Distance.** Latitude and longitude are angles. Convert to radians before trigonometry.

```python
import numpy as np
def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * np.arcsin(np.sqrt(a))
```

At 52° north, 0.001° of latitude is about 111 m and 0.001° of longitude about 68 m.

**Cells.** A record shows the cell a phone used, not where the phone was. A cell covers a sector (an azimuth plus or minus half the beam width) up to a range that depends on the technology and the surroundings. "Could this cell have served this place?" is a question of distance **and** bearing. A cell id is valid within a period; ids get renumbered.

**Trackers.** Expect gaps (indoors, empty battery), single bad fixes (a jump and back), and a different clock (often UTC). Stops are periods with low speed and little movement, not single points.

**Areas.** A geofence can be a circle (distance below a radius) or a polygon. Choose the radius from the accuracy of the source, and report it.

**Maps.** A plain matplotlib scatter of longitude against latitude, with `ax.set_aspect(1 / np.cos(np.radians(52)))`, is often enough for a check.
