---
file: cdr_provider_a.csv
title: Call records, provider A
group: Telecom
---
Historical traffic data for numbers requested from provider A, January to early June 2026. Each row is one event of a requested number (`target`), with the cell and handset of that number at that moment.

| column | meaning |
| --- | --- |
| target | The requested number this row was delivered for |
| a_number | Calling or sending party |
| b_number | Called or receiving party; empty for data sessions |
| start_local | Start time, local time (Europe/Amsterdam) |
| duration_s | Duration in seconds; 0 for SMS |
| event_type | `voice`, `sms` or `data` |
| cell_id | Cell used by the **target**, see `cell_sites.csv` |
| imei, imsi | Handset and SIM of the target |

**Notes.** When two requested numbers talk to each other, the event appears once under each target, with different cells.
