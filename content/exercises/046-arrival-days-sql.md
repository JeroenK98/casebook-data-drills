---
id: 46
title: Arrival days in SQL
type: translate
lang: sql
week: 9
phase: 3
data: [roster_changes.csv, vessel_calls.csv]
skills: [subqueries, CASE in aggregates, translating pandas]
minutes: 20
---
## New

`SUM(CASE WHEN ... THEN 1 ELSE 0 END)` counts the rows that meet a condition, within each group. `substr(text, start, length)` cuts text; positions start at 1: `substr('2026-03-12 08:15', 1, 10)` is the date.

## Task

Translate the first two parts of "Night shifts on arrival days" into one SQL query. The tables are `changes` (the roster changes) and `calls` (the vessel calls).

Return `personnel_no`, `n_night_changes`, `n_on_arrival_day` and `n_same_day`, for every person with at least one change to a night shift, sorted by `n_on_arrival_day` and `n_night_changes` from high to low, then by `personnel_no`.

For reference, the pandas version:

```python
arrival_days = set(calls[(calls["service"] == "WCSA") & (calls["terminal"] == "VCT")]["ata"].str[:10])
nights = changes[changes["new_shift"] == "N"].copy()
nights["on_arrival"] = nights["date"].isin(arrival_days)
nights["same_day"] = nights["requested_at"].str[:10] == nights["date"]
per_person = nights.groupby("personnel_no").agg(
    n_night_changes=("date", "size"), n_on_arrival_day=("on_arrival", "sum"), n_same_day=("same_day", "sum"))
```

## Setup

```python
import sqlite3
import pandas as pd

con = sqlite3.connect(":memory:")
pd.read_csv("data/roster_changes.csv", dtype=str).to_sql("changes", con, index=False)
pd.read_csv("data/vessel_calls.csv", dtype=str).to_sql("calls", con, index=False)
```

## Starter

```sql
SELECT personnel_no, COUNT(*) AS n_night_changes
FROM changes
WHERE new_shift = 'N'
GROUP BY personnel_no
```

## Solution

```sql
SELECT personnel_no,
       COUNT(*) AS n_night_changes,
       SUM(CASE WHEN date IN (SELECT substr(ata, 1, 10) FROM calls
                              WHERE service = 'WCSA' AND terminal = 'VCT')
                THEN 1 ELSE 0 END) AS n_on_arrival_day,
       SUM(CASE WHEN substr(requested_at, 1, 10) = date THEN 1 ELSE 0 END) AS n_same_day
FROM changes
WHERE new_shift = 'N'
GROUP BY personnel_no
ORDER BY n_on_arrival_day DESC, n_night_changes DESC, personnel_no
```

## Check

```python
c.frame("result", order=True)
```

## Wrong: join instead of IN

```sql
SELECT ch.personnel_no,
       COUNT(*) AS n_night_changes,
       SUM(CASE WHEN ca.call_id IS NOT NULL THEN 1 ELSE 0 END) AS n_on_arrival_day,
       SUM(CASE WHEN substr(ch.requested_at, 1, 10) = ch.date THEN 1 ELSE 0 END) AS n_same_day
FROM changes AS ch
LEFT JOIN calls AS ca
       ON substr(ca.ata, 1, 10) = ch.date
WHERE ch.new_shift = 'N'
GROUP BY ch.personnel_no
ORDER BY n_on_arrival_day DESC, n_night_changes DESC, ch.personnel_no
```

## Wrong: every service

```sql
SELECT personnel_no,
       COUNT(*) AS n_night_changes,
       SUM(CASE WHEN date IN (SELECT substr(ata, 1, 10) FROM calls WHERE terminal = 'VCT') THEN 1 ELSE 0 END) AS n_on_arrival_day,
       SUM(CASE WHEN substr(requested_at, 1, 10) = date THEN 1 ELSE 0 END) AS n_same_day
FROM changes
WHERE new_shift = 'N'
GROUP BY personnel_no
ORDER BY n_on_arrival_day DESC, n_night_changes DESC, personnel_no
```

## Hints

1. A True/False column summed in pandas is `SUM(CASE WHEN ... THEN 1 ELSE 0 END)` in SQL.
2. `isin(arrival_days)` becomes `IN (SELECT ... FROM calls WHERE ...)`.
3. `.str[:10]` becomes `substr(column, 1, 10)`. SQLite counts from 1.

## Explanation

The wrong answer joins the calls instead of testing membership. On a day when two vessels arrived, the change is joined twice and counted twice in **every** column, including `n_night_changes`. It also forgot the `WCSA`/`VCT` conditions. A membership test (`IN`, `EXISTS`) can never multiply rows; a join can. When you only need to know *whether* something matches, not *what* matches, use a membership test.
