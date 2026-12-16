---
file: forklift_telematics.csv
title: Forklift telematics
group: Work and access
---
Events logged by the units on the 20 reach trucks of warehouse W2, April and May 2026. The operator logs in with a badge at the start of a shift.

| column | meaning |
| --- | --- |
| truck_id | `FL01`–`FL20` |
| operator_badge | Badge used to log in |
| timestamp | Local time |
| event | `login`, `logout`, `move`, `lift`, `drop`, `idle`, `impact` |
| zone | Where the truck was: rack location `A-01` to `H-20`, inbound docks `D1`–`D4`, outbound docks `D5`–`D8`, staging lanes `S1`–`S4`, or `CHARGE` |
| load_kg | Weight on the forks |

**Notes.** A generic badge `B000000` hangs next to the charging station for when someone forgets their own.
