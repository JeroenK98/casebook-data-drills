---
file: subscriptions.csv
title: Subscriptions
group: Telecom
---
Subscriber records from the three mobile providers (A, B, C), merged. One row per subscription period of a number. A number that moved to another provider (number porting) has two rows with different IMSIs.

| column | meaning |
| --- | --- |
| msisdn | Phone number in E.164 format, `+3160` and seven digits (a fictional range) |
| imsi | SIM identity. The first five digits identify the provider: `20490` A, `20491` B, `20492` C |
| provider | `A`, `B` or `C` |
| start_date, end_date | ISO dates; `end_date` empty if still active |
| owner_person_id | Registered subscriber; empty for prepaid cards bought without registration |
| contract | `postpaid`, `business` or `prepaid` |
