---
id: 2
title: Long calls of one number
type: build
lang: sql
week: 1
phase: 1
data: [cdr_provider_a.csv]
skills: [SELECT, WHERE, ORDER BY]
minutes: 15
---
## New

Your first SQL. A query asks a table for rows and columns, in this order:

```sql
SELECT container, origin_country, declared_gross_kg   -- which columns (* = all)
FROM manifests                                         -- which table
WHERE origin_country = 'EC'                            -- which rows
  AND declared_gross_kg > 25000                        -- more conditions with AND
ORDER BY declared_gross_kg DESC                        -- sort; DESC = highest first
```

Text goes between single quotes, numbers without. Start with `SELECT * FROM cdr LIMIT 10` to see the table, then add one condition at a time and press Run after each.

Where does `cdr` come from? The code under *Prepared before your code runs* in the Data tab reads the CSV file and puts it in a small database as table `cdr`; your query runs on that, and its result becomes `result`. Full explanation in [SQL from zero](#/reference/00b-sql-from-zero).

## Task

A colleague asks: *which long phone calls did `+31600712569` make or receive?* "Long" means more than five minutes.

The call records of provider A are loaded into a SQLite table called `cdr` (see the Data tab for how). Write **one query** that returns, for this target only:

- voice calls only,
- longer than 300 seconds,
- the columns `start_local`, `a_number`, `b_number`, `duration_s`,
- sorted with the longest call first.

The result of your query becomes the variable `result` automatically.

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
SELECT *
FROM cdr
LIMIT 10
```

## Solution

```sql
SELECT start_local, a_number, b_number, duration_s
FROM cdr
WHERE target = '+31600712569'
  AND event_type = 'voice'
  AND duration_s > 300
ORDER BY duration_s DESC
```

## Check

```python
c.frame("result", order=True, rows_msg="Did you keep only voice calls of this target, longer than 300 seconds?")
```

## Wrong: data sessions included

```sql
SELECT start_local, a_number, b_number, duration_s
FROM cdr
WHERE target = '+31600712569' AND duration_s > 300
ORDER BY duration_s DESC
```

## Wrong: shortest first

```sql
SELECT start_local, a_number, b_number, duration_s
FROM cdr
WHERE target = '+31600712569' AND event_type = 'voice' AND duration_s > 300
ORDER BY duration_s
```

## Wrong: every target

```sql
SELECT start_local, a_number, b_number, duration_s
FROM cdr
WHERE event_type = 'voice' AND duration_s > 300
ORDER BY duration_s DESC
```

## Hints

1. Start with `SELECT * FROM cdr LIMIT 10` to see the columns, then narrow down step by step.
2. You need three conditions in `WHERE`, joined with `AND`. Text values go between single quotes.
3. Data sessions also have a duration. `ORDER BY duration_s DESC` puts the longest first.

## Explanation

The trap here is that `duration_s` is filled for data sessions too: a phone that keeps a data connection open for twenty minutes is not a twenty-minute call. Always check what a column means for each kind of row before filtering on it.

"More than five minutes" is `> 300`, not `>= 300`. A call of exactly 300 seconds is five minutes, not more. These boundaries matter when a colleague later tries to reproduce your number.
