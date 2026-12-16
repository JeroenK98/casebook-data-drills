---
file: anpr_reads.csv
title: ANPR reads
group: Vehicles and movement
---
Every plate read by the cameras between 1 March and 20 April 2026.

| column | meaning |
| --- | --- |
| camera_id | See `anpr_cameras.csv` |
| timestamp | Camera clock, local time |
| plate_read | Plate as recognised by the camera software, without dashes |
| confidence | Recognition confidence, 0–1 |
| lane | Lane 1 or 2 |
| direction | Compass direction of travel |

**Notes.** Recognition is imperfect: characters can be misread, and some passing vehicles are not read at all. Camera clocks are synchronised by the maintenance contractor "periodically".
