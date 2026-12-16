---
file: handset_history.csv
title: Handset history
group: Telecom
---
Which handset (IMEI) each SIM (IMSI) was seen in, and when. A SIM moved to another phone gets a new row; a phone that takes another SIM shows the same IMEI under a different IMSI.

| column | meaning |
| --- | --- |
| imsi | SIM identity |
| imei | Handset identity, 15 digits; the last digit is a Luhn check digit. The first eight digits (type allocation code) identify the model |
| first_seen, last_seen | ISO dates; `last_seen` empty if still in use |

**Handset models.** `99001234` Lumo L5, `99001250` Lumo L7 Pro, `99011870` Vexa V12, `99011902` Vexa V14 Lite, `99020455` Orra One, `99033001` Tikko T3 basic (feature phone), `99033017` Tikko T4 flip (feature phone).
