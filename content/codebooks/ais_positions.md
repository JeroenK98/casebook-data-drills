---
file: ais_positions.csv
title: AIS positions
group: Port and logistics
---
Position messages broadcast by the vessels in the six hours before arrival, while moored, and in the three hours after departure.

| column | meaning |
| --- | --- |
| mmsi | Vessel radio identity, see `vessel_calls.csv` |
| timestamp_utc | **UTC** |
| lat, lon | Position |
| sog_knots | Speed over ground |
| cog | Course over ground, degrees |
| nav_status | Navigational status as set by the crew |
