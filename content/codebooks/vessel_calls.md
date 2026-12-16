---
file: vessel_calls.csv
title: Vessel calls
group: Port and logistics
---
Calls of sea-going vessels at the container terminal (VCT) and the reefer terminal (Fruitkade), January to June 2026.

| column | meaning |
| --- | --- |
| call_id | Key |
| vessel, imo, mmsi | Vessel name, IMO number (seven digits, the last a check digit), radio identity |
| service | The liner service, for example `WCSA` (west coast South America) |
| voyage | Voyage code |
| previous_ports | Ports of the service before Veldhaven, UN/LOCODEs separated by `;` |
| terminal, quay | Where the vessel berthed |
| eta_first, eta_last | First and last announced arrival time |
| ata, atd | Actual arrival and departure |

All times local.
