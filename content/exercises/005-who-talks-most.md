---
id: 5
title: Who talks to whom most
type: build
lang: sql
week: 1
phase: 1
data: [cdr_provider_a.csv]
skills: [GROUP BY, COUNT, HAVING]
minutes: 20
---
## New

**Counting per group.** `GROUP BY` makes one result row per value; `COUNT(*)` counts the rows in each group; `AS` names the result column:

```sql
SELECT origin_country, COUNT(*) AS n
FROM manifests
WHERE container_type IN ('45R1', '22R1')     -- IN: one of several values (reefers)
GROUP BY origin_country
HAVING COUNT(*) >= 100                        -- keep only groups with at least 100 rows
ORDER BY n DESC, origin_country               -- ties: alphabetical
```

`WHERE` filters rows *before* grouping, `HAVING` filters groups *after*. See [SQL from zero](#/reference/00b-sql-from-zero).

## Task

The most frequent contacts of a number are usually its inner circle. For target `+31609876972`, find the numbers it **contacted itself** (outgoing voice calls and SMS, so the target is the `a_number`) at least 25 times.

Return the columns `b_number` and `n` (the number of contacts), with the most frequent contact first. When two numbers have the same `n`, sort them by `b_number`.

## Setup

```python
import sqlite3
import pandas as pd

con = sqlite3.connect(":memory:")
cdr = pd.read_csv("data/cdr_provider_a.csv", dtype={"target": str, "a_number": str, "b_number": str, "imei": str, "imsi": str})
cdr.to_sql("cdr", con, index=False)
```

## Starter

```sql
SELECT b_number, COUNT(*) AS n
FROM cdr
WHERE target = '+31609876972'
GROUP BY b_number
```

## Solution

```sql
SELECT b_number, COUNT(*) AS n
FROM cdr
WHERE target = '+31609876972'
  AND a_number = '+31609876972'
  AND event_type IN ('voice', 'sms')
GROUP BY b_number
HAVING COUNT(*) >= 25
ORDER BY n DESC, b_number
```

## Check

```python
c.frame("result", order=True)
```

## Wrong: incoming included

```sql
SELECT b_number, COUNT(*) AS n
FROM cdr
WHERE target = '+31609876972' AND event_type IN ('voice', 'sms')
GROUP BY b_number
HAVING COUNT(*) >= 25
ORDER BY n DESC, b_number
```

## Wrong: data sessions included

```sql
SELECT b_number, COUNT(*) AS n
FROM cdr
WHERE target = '+31609876972' AND a_number = '+31609876972'
GROUP BY b_number
HAVING COUNT(*) >= 25
ORDER BY n DESC, b_number
```

## Hints

1. Outgoing means the target is the calling party: `a_number = '+31609876972'`.
2. Data sessions have no `b_number`; they would form a group of their own with an empty number.
3. A condition on a count goes in `HAVING`, after `GROUP BY`. `WHERE` filters rows before they are grouped.

## Explanation

`WHERE` works on rows, `HAVING` on groups. That is why `COUNT(*)` cannot appear in `WHERE`: when `WHERE` runs, the groups do not exist yet.

Leaving out the direction would count incoming calls too, and when the target receives calls, `b_number` *is* the target. Its own number would then top the list of its contacts.
