---
file: cdr_provider_b.csv
title: Call records, provider B
group: Telecom
---
Historical traffic data from provider B, in the provider's own export format. **Semicolon-separated.**

| column | meaning |
| --- | --- |
| TARGET_MSISDN | Requested number, without `+` |
| A_NR, B_NR | Parties, written as the switch logged them |
| START_UTC, END_UTC | ISO 8601 timestamps in **UTC** |
| TYPE | `MOC/MTC` (voice), `SMS`, `GPRS` (data) |
| CELL_START, CELL_END | Cell at the start and at the end of the event |
| IMEI | Handset of the target |
| DIRECTION | `O` outgoing, `I` incoming, seen from the target |
