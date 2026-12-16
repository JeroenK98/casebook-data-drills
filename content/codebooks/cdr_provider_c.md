---
file: cdr_provider_c.xlsx
title: Call records, provider C
group: Telecom
---
Historical traffic data from provider C, delivered as an Excel workbook with a title block above the table and a closing line below it. Column names are in Dutch.

| column | meaning |
| --- | --- |
| Doelnummer | Requested number, national notation (`06...`) |
| Datum | Date, `dd-mm-yyyy`, stored as text |
| Tijd | Time, `HH:MM:SS`, local time |
| Richting | `uitgaand` (outgoing) or `inkomend` (incoming) |
| Andere partij | The other number; empty for data. Stored by Excel as a number |
| Duur (sec) | Duration in seconds |
| Soort | `spraak` (voice), `sms` or `data` |
| Celid | Cell of the target |
| IMEI | Handset of the target |
