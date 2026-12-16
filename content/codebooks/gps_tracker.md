---
file: gps_tracker.csv
title: GPS trackers
group: Vehicles and movement
---
Positions sent by three battery-powered trackers, April and May 2026. A tracker reports about every 30 seconds while moving and about every 15 minutes while stationary.

| column | meaning |
| --- | --- |
| device_id | Tracker |
| timestamp_utc | Fix time in **UTC** |
| lat, lon | Position (accuracy roughly 5–20 m) |
| speed_kmh | Speed from the GPS chip |
| battery_pct | Remaining battery |

**Notes.** No fix is possible indoors or underground. An empty battery means no data until it is replaced.
