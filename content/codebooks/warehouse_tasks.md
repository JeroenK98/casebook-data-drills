---
file: warehouse_tasks.csv
title: Warehouse tasks
group: Work and access
---
Tasks issued by the warehouse management system of W2 to the reach trucks, April and May 2026.

| column | meaning |
| --- | --- |
| task_id | Key |
| task_type | `put-away`, `replenishment`, `to staging`, `loading` |
| from_location, to_location | Zones as in the telematics |
| planned_time, done_time | Local time |
| truck_id | Truck that carried out the task |
| operator_badge | Badge of the assigned operator |
