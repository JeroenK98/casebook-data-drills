---
file: terminal_events.csv
title: Terminal events
group: Port and logistics
---
Container handling events from the terminal operating systems of VCT and Fruitkade.

| column | meaning |
| --- | --- |
| event_id | Key |
| container | Container number |
| event | `discharge`, `stack`, `stack move`, `position change`, `reefer plug-in`, `reefer plug-out`, `inspection`, `gate-out`, `load` |
| timestamp | When the event happened, local time |
| position | Yard position `block-row-bay-tier` (for example `R07-12-04-2`), a vessel bay, `GATE` or `SCAN-1` |
| equipment | Crane (`QC..`, `MHC..`), straddle carrier (`SC..`), forklift (`FL..`), or `TOS` for a change made in the planning system |
| operator_badge | Badge of the operator or planner |
| work_order | The order the move was made for |
| logged_at | When the event was recorded in the system |
| terminal | `VCT` or `FRUIT` |

**Notes.** A `position change` is a planner changing where a container should go; the physical move is a separate `stack move`. Blocks `R01`–`R07` are reefer blocks with power points.
