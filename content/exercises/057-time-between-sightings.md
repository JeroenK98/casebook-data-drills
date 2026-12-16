---
id: 57
title: Time between sightings
type: build
lang: sql
week: 11
phase: 4
data: [anpr_reads.csv]
skills: [window functions, LAG, PARTITION BY, julianday]
minutes: 25
---
## New

Four new things in one query:

- `julianday(t)` gives a time as a day number with decimals; the difference of two is in days, so `* 24 * 60` gives minutes.
- A **window function** `LAG(col) OVER (PARTITION BY x ORDER BY t)` gives the previous row's value within each `x`, like pandas' `groupby().shift()`.
- `WITH name AS (SELECT ...)` names a subquery (a *CTE*) so the next query can use it like a table.
- `ROUND(x, 1)`; and `IS NULL` / `IS NOT NULL` to test for missing values (`= NULL` never matches).

```sql
WITH seen AS (
  SELECT plate_read, timestamp,
         LAG(timestamp) OVER (PARTITION BY plate_read ORDER BY timestamp) AS prev
  FROM reads
)
SELECT plate_read, ROUND((julianday(timestamp) - julianday(prev)) * 24 * 60, 1) AS minutes
FROM seen WHERE prev IS NOT NULL
```

## Task

In the night of **28 to 29 March 2026**, between 00:00 and 05:00 on 29 March (local clock), which vehicles were read by a camera and then **not read again for more than 30 minutes**, but were read again later that night?

For every read in that window, find the previous read of the **same plate** in the same window. Return the pairs where the time between them is more than 30 minutes, with the columns `plate_read`, `prev_camera`, `prev_time`, `camera_id`, `timestamp` and `minutes` (rounded to 1 decimal, computed from the clock times), sorted by `minutes` from high to low.

## Setup

```python
import sqlite3
import pandas as pd

con = sqlite3.connect(":memory:")
pd.read_csv("data/anpr_reads.csv").to_sql("reads", con, index=False)
```

## Starter

```sql
SELECT plate_read, camera_id, timestamp
FROM reads
WHERE timestamp >= '2026-03-29 00:00' AND timestamp < '2026-03-29 05:00'
ORDER BY plate_read, timestamp
LIMIT 50
```

## Solution

```sql
WITH night AS (
    SELECT plate_read, camera_id, timestamp,
           LAG(camera_id) OVER (PARTITION BY plate_read ORDER BY timestamp) AS prev_camera,
           LAG(timestamp) OVER (PARTITION BY plate_read ORDER BY timestamp) AS prev_time
    FROM reads
    WHERE timestamp >= '2026-03-29 00:00' AND timestamp < '2026-03-29 05:00'
)
SELECT plate_read, prev_camera, prev_time, camera_id, timestamp,
       ROUND((julianday(timestamp) - julianday(prev_time)) * 24 * 60, 1) AS minutes
FROM night
WHERE prev_time IS NOT NULL
  AND (julianday(timestamp) - julianday(prev_time)) * 24 * 60 > 30
ORDER BY minutes DESC
```

## Check

```python
c.frame("result", order=True, tol=1e-3)
```

## Wrong: no PARTITION BY

```sql
WITH night AS (
    SELECT plate_read, camera_id, timestamp,
           LAG(camera_id) OVER (ORDER BY timestamp) AS prev_camera,
           LAG(timestamp) OVER (ORDER BY timestamp) AS prev_time
    FROM reads
    WHERE timestamp >= '2026-03-29 00:00' AND timestamp < '2026-03-29 05:00'
)
SELECT plate_read, prev_camera, prev_time, camera_id, timestamp,
       ROUND((julianday(timestamp) - julianday(prev_time)) * 24 * 60, 1) AS minutes
FROM night
WHERE prev_time IS NOT NULL AND (julianday(timestamp) - julianday(prev_time)) * 24 * 60 > 30
ORDER BY minutes DESC
```

## Wrong: window filtered after LAG

```sql
WITH night AS (
    SELECT plate_read, camera_id, timestamp,
           LAG(camera_id) OVER (PARTITION BY plate_read ORDER BY timestamp) AS prev_camera,
           LAG(timestamp) OVER (PARTITION BY plate_read ORDER BY timestamp) AS prev_time
    FROM reads
)
SELECT plate_read, prev_camera, prev_time, camera_id, timestamp,
       ROUND((julianday(timestamp) - julianday(prev_time)) * 24 * 60, 1) AS minutes
FROM night
WHERE timestamp >= '2026-03-29 00:00' AND timestamp < '2026-03-29 05:00'
  AND prev_time IS NOT NULL AND (julianday(timestamp) - julianday(prev_time)) * 24 * 60 > 30
ORDER BY minutes DESC
```

## Hints

1. `LAG(column) OVER (PARTITION BY plate_read ORDER BY timestamp)` gives the value of the previous row of the same plate.
2. A window function cannot be used in `WHERE` of the same query. Compute it in a `WITH` block, then filter outside.
3. `julianday(t2) - julianday(t1)` is the difference in days; times 24 × 60 gives minutes.

## Explanation

Window functions add information from neighbouring rows without collapsing them, like `shift` in pandas. `PARTITION BY` is the `groupby`: without it, "the previous read" is the previous read of *any* vehicle, which means nothing.

Where you filter matters as well. Filtering inside the `WITH` block asks "the previous read *in this night*"; filtering outside asks "the previous read *ever*", which turns a car's first read of the night into a gap of a day or a week.

Look at the top row and remember "The night the clock changed". The clock minutes include the hour that did not exist that night, so the van stood still for 45 minutes, not 105. `julianday` on local clock times has the same blind spot as naive timestamps in pandas.
