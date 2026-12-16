---
id: 39
title: The subscriber at the time, in SQL
type: build
lang: sql
week: 8
phase: 3
data: [cdr_provider_a.csv, subscriptions.csv]
skills: [range joins, BETWEEN, COALESCE, NULL end dates]
minutes: 25
---
## New

`BETWEEN a AND b` is `>= a AND <= b` (both ends included). `COALESCE(x, y)` gives `x`, or `y` when `x` is `NULL`: useful for an open end date.

```sql
SELECT * FROM subscriptions
WHERE '2026-03-12' BETWEEN start_date AND COALESCE(end_date, '9999-12-31')
```

The comparison works on text because the dates are written `yyyy-mm-dd`.

## Task

The same question as in the last exercise, now in SQL, where a range join can be written directly.

For target `+31603296553`, count the voice and sms events per other number and **owner at the time**. Return `other`, `owner_person_id` and `n`, sorted by `n` from high to low, then by `other`, then by `owner_person_id`. Events whose other number had no registered owner on that day must be included, with an empty owner.

In the tables, `cdr` has the column `other` already, and `day` (`yyyy-mm-dd`).

## Setup

```python
import sqlite3
import pandas as pd

con = sqlite3.connect(":memory:")
cdr = pd.read_csv("data/cdr_provider_a.csv", dtype=str)
cdr = cdr[cdr["event_type"] != "data"].copy()
cdr["other"] = cdr["b_number"].where(cdr["a_number"] == cdr["target"], cdr["a_number"])
cdr["day"] = cdr["start_local"].str[:10]
cdr.to_sql("cdr", con, index=False)
pd.read_csv("data/subscriptions.csv", dtype=str).to_sql("subscriptions", con, index=False)
```

## Starter

```sql
SELECT c.other, s.owner_person_id, COUNT(*) AS n
FROM cdr AS c
JOIN subscriptions AS s ON s.msisdn = c.other
WHERE c.target = '+31603296553'
GROUP BY c.other, s.owner_person_id
ORDER BY n DESC
```

## Solution

```sql
SELECT c.other, s.owner_person_id, COUNT(*) AS n
FROM cdr AS c
LEFT JOIN subscriptions AS s
       ON s.msisdn = c.other
      AND c.day BETWEEN s.start_date AND COALESCE(s.end_date, '9999-12-31')
WHERE c.target = '+31603296553'
GROUP BY c.other, s.owner_person_id
ORDER BY n DESC, c.other, s.owner_person_id
```

## Check

```python
c.frame("result", rows_msg="One row per other number and owner at the time.")
```

## Wrong: NULL end dates fall out

```sql
SELECT c.other, s.owner_person_id, COUNT(*) AS n
FROM cdr AS c
LEFT JOIN subscriptions AS s
       ON s.msisdn = c.other AND c.day BETWEEN s.start_date AND s.end_date
WHERE c.target = '+31603296553'
GROUP BY c.other, s.owner_person_id
ORDER BY n DESC, c.other, s.owner_person_id
```

## Wrong: no date condition

```sql
SELECT c.other, s.owner_person_id, COUNT(*) AS n
FROM cdr AS c
LEFT JOIN subscriptions AS s ON s.msisdn = c.other
WHERE c.target = '+31603296553'
GROUP BY c.other, s.owner_person_id
ORDER BY n DESC, c.other, s.owner_person_id
```

## Hints

1. Run the starter and compare the total of `n` with the number of events for this target. Why is it higher?
2. The date condition belongs in the `ON` clause of a `LEFT JOIN`, for the reason you saw in "The left join that wasn't".
3. `COALESCE(s.end_date, '9999-12-31')` gives an open end date a value that is always later.

## Explanation

`x BETWEEN a AND NULL` is never true, so without `COALESCE` the subscriptions that are still running cannot match. With a left join, the events stay, but without owner: the result looks complete and says "no owner" for most of the contacts.

Without any date condition, every event with a number that changed hands is counted once for each owner it ever had: the totals go up, and calls are put to people who did not have the number yet. And if you put the date condition in `WHERE` instead of `ON`, events whose other number had no subscription at all on that day would drop out. In this target's data that happens to make no difference, which is exactly why such a bug survives: it waits for the data where it does. Every part of this query appeared in an earlier exercise; the skill is in putting them together.
