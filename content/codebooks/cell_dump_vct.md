---
file: cell_dump_vct.csv
title: Cell dump, container terminal
group: Telecom
---
All events registered on the cells around the container terminal's landside fence during two night windows (00:30–04:30), requested from all three providers and merged.

| column | meaning |
| --- | --- |
| msisdn, imsi, imei | Identity of the phone |
| provider | `A`, `B` or `C` |
| timestamp | Local time |
| cell_id | Cell |
| event_type | `voice`, `sms`, `data` or `location update` |
| dump_request | Which request the row belongs to (`VD-mmdd`, the date the night started) |

**Notes.** Many phones in a cell dump belong to people with an ordinary reason to be there, such as night-shift workers and passing drivers.
