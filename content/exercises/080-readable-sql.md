---
id: 80
title: Readable SQL
type: build
lang: sql
week: 16
phase: 6
data: [terminal_events.csv, manifests.csv]
skills: [common table expressions, conditional counts, julianday]
minutes: 35
---
## New

`LOWER(text)` and `UPPER(text)` change case, for comparing names written in different ways. This exercise is about layout: one clause per line, CTEs instead of nested subqueries, and names that say what a column holds.

## Task

A long SQL query with subqueries inside subqueries is hard to check. A **common table expression** (CTE) gives each step a name: `WITH step1 AS (...), step2 AS (...) SELECT ... FROM step2`.

Write one query, built from CTEs, that returns for every container whose consignee is **Kreekhof Fresh Trading** (in whatever spelling: the name starts with `kreekhof fresh`, ignoring case):

- `container`, `call_id`;
- `discharged` and `gate_out`: the time of the `discharge` and the `gate-out` event;
- `dwell_h`: hours between the two, rounded to 1 decimal;
- `n_moves`: the number of `stack move` events;
- `n_moves_no_order`: the number of `stack move` events **without** a work order;

sorted by `discharged`.

## Setup

```python
import sqlite3
import pandas as pd

con = sqlite3.connect(":memory:")
pd.read_csv("data/terminal_events.csv").to_sql("events", con, index=False)
pd.read_csv("data/manifests.csv").to_sql("manifests", con, index=False)
```

## Starter

```sql
WITH boxes AS (
    SELECT container, call_id
    FROM manifests
    WHERE ...
)
SELECT *
FROM boxes
```

## Solution

```sql
WITH boxes AS (
    SELECT container, call_id
    FROM manifests
    WHERE LOWER(consignee) LIKE 'kreekhof fresh%'
),
ev AS (
    SELECT e.*
    FROM events AS e
    JOIN boxes AS b ON b.container = e.container
),
per_box AS (
    SELECT container,
           MAX(CASE WHEN event = 'discharge' THEN timestamp END) AS discharged,
           MAX(CASE WHEN event = 'gate-out' THEN timestamp END) AS gate_out,
           SUM(CASE WHEN event = 'stack move' THEN 1 ELSE 0 END) AS n_moves,
           SUM(CASE WHEN event = 'stack move' AND work_order IS NULL THEN 1 ELSE 0 END) AS n_moves_no_order
    FROM ev
    GROUP BY container
)
SELECT b.container, b.call_id, p.discharged, p.gate_out,
       ROUND((julianday(p.gate_out) - julianday(p.discharged)) * 24, 1) AS dwell_h,
       p.n_moves, p.n_moves_no_order
FROM boxes AS b
JOIN per_box AS p ON p.container = b.container
ORDER BY p.discharged
```

## Check

```python
c.frame("result", order=True, tol=0.05)
```

## Wrong: case not ignored

```sql
WITH boxes AS (
    SELECT container, call_id FROM manifests WHERE consignee LIKE 'Kreekhof Fresh%' AND consignee GLOB 'Kreekhof Fresh*'
),
per_box AS (
    SELECT e.container,
           MAX(CASE WHEN event = 'discharge' THEN timestamp END) AS discharged,
           MAX(CASE WHEN event = 'gate-out' THEN timestamp END) AS gate_out,
           SUM(CASE WHEN event = 'stack move' THEN 1 ELSE 0 END) AS n_moves,
           SUM(CASE WHEN event = 'stack move' AND work_order IS NULL THEN 1 ELSE 0 END) AS n_moves_no_order
    FROM events AS e JOIN boxes AS b ON b.container = e.container
    GROUP BY e.container
)
SELECT b.container, b.call_id, p.discharged, p.gate_out, ROUND((julianday(p.gate_out) - julianday(p.discharged)) * 24, 1) AS dwell_h, p.n_moves, p.n_moves_no_order
FROM boxes AS b JOIN per_box AS p ON p.container = b.container
ORDER BY p.discharged
```

## Wrong: COUNT of a condition

```sql
WITH boxes AS (
    SELECT container, call_id FROM manifests WHERE LOWER(consignee) LIKE 'kreekhof fresh%'
),
per_box AS (
    SELECT e.container,
           MAX(CASE WHEN event = 'discharge' THEN timestamp END) AS discharged,
           MAX(CASE WHEN event = 'gate-out' THEN timestamp END) AS gate_out,
           SUM(CASE WHEN event = 'stack move' THEN 1 ELSE 0 END) AS n_moves,
           COUNT(event = 'stack move' AND work_order IS NULL) AS n_moves_no_order
    FROM events AS e JOIN boxes AS b ON b.container = e.container
    GROUP BY e.container
)
SELECT b.container, b.call_id, p.discharged, p.gate_out, ROUND((julianday(p.gate_out) - julianday(p.discharged)) * 24, 1) AS dwell_h, p.n_moves, p.n_moves_no_order
FROM boxes AS b JOIN per_box AS p ON p.container = b.container
ORDER BY p.discharged
```

## Hints

1. Three steps: the containers (`boxes`), their events, and one row per container (`per_box`). Then a final `SELECT` that joins and computes.
2. One value per container from many rows: `MAX(CASE WHEN event = 'discharge' THEN timestamp END)`.
3. `COUNT(x)` counts the rows where `x` is not empty, and a false condition is `0`, not empty. Count with `SUM(CASE WHEN ... THEN 1 ELSE 0 END)`.
4. `julianday(t2) - julianday(t1)` is a difference in days.

## Explanation

Each CTE is a small table with a name that says what it holds. You can check them one at a time: replace the final `SELECT` with `SELECT * FROM boxes` and look. That is the main benefit; that the query is also easier for a colleague to read follows from it.

In the result, a handful of containers stand out: stack moves without a work order, at night, by the same machine. Moves without an order happen (a driver clears a lane for a colleague), but they are rare, and in this list they cluster on the shipment nights you know from earlier phases.

`COUNT(condition)` is a common SQL mistake: it counts every row, because `0` is a value. It gives no error, only a number that is too high.
