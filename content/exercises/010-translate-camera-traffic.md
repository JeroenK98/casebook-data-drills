---
id: 10
title: "From pandas to SQL: camera traffic"
type: translate
lang: sql
week: 2
phase: 1
data: [anpr_reads.csv]
skills: [COUNT, COUNT DISTINCT, date filters in SQL]
minutes: 20
---
## Task

Rewrite this pandas code as one SQL query against the table `reads`. Your query must return the same table: the columns `camera_id`, `n_reads` and `n_plates`, sorted by `camera_id`.

```python
reads = pd.read_csv("data/anpr_reads.csv")
march = reads[(reads["timestamp"] >= "2026-03-01") & (reads["timestamp"] < "2026-04-01")]
result = (march.groupby("camera_id")
               .agg(n_reads=("plate_read", "size"), n_plates=("plate_read", "nunique"))
               .reset_index()
               .sort_values("camera_id"))
```

In the table, `timestamp` is text in the form `2026-03-05 02:14:33`.

## Setup

```python
import sqlite3
import pandas as pd

con = sqlite3.connect(":memory:")
pd.read_csv("data/anpr_reads.csv").to_sql("reads", con, index=False)
```

## Starter

```sql
SELECT camera_id
FROM reads
```

## Solution

```sql
SELECT camera_id,
       COUNT(*) AS n_reads,
       COUNT(DISTINCT plate_read) AS n_plates
FROM reads
WHERE timestamp >= '2026-03-01' AND timestamp < '2026-04-01'
GROUP BY camera_id
ORDER BY camera_id
```

## Check

```python
c.frame("result", order=True)
```

## Wrong: distinct missing

```sql
SELECT camera_id, COUNT(*) AS n_reads, COUNT(plate_read) AS n_plates
FROM reads
WHERE timestamp >= '2026-03-01' AND timestamp < '2026-04-01'
GROUP BY camera_id
ORDER BY camera_id
```

## Wrong: last day of March lost

```sql
SELECT camera_id, COUNT(*) AS n_reads, COUNT(DISTINCT plate_read) AS n_plates
FROM reads
WHERE timestamp BETWEEN '2026-03-01' AND '2026-03-31'
GROUP BY camera_id
ORDER BY camera_id
```

## Hints

1. `size` becomes `COUNT(*)`, `nunique` becomes `COUNT(DISTINCT ...)`.
2. ISO timestamps stored as text compare correctly as text, so the same comparisons work in SQL.
3. Watch the end of the range: `'2026-03-31 14:00:00'` is larger than `'2026-03-31'`.

## Explanation

`BETWEEN '2026-03-01' AND '2026-03-31'` looks right but stops at the first moment of 31 March: every read later that day is text that sorts *after* `'2026-03-31'`. A half-open range (`>= start AND < next day`) is the safe way to select a period, in SQL and in pandas alike.
