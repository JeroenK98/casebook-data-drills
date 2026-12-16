---
id: 34
title: Boxes still on the terminal
type: build
lang: sql
week: 7
phase: 3
data: [terminal_events.csv]
skills: [NOT EXISTS, LEFT JOIN ... IS NULL, correlated subqueries]
minutes: 25
---
## New

A **subquery** is a query inside a query. `NOT EXISTS (...)` keeps a row when the subquery finds nothing for it:

```sql
SELECT c.call_id, c.vessel
FROM vessel_calls AS c
WHERE NOT EXISTS (
    SELECT 1 FROM manifests AS m
    WHERE m.call_id = c.call_id          -- linked to the outer row
)
```

This reads as "calls with no manifest". `AS c` gives the table a short name, so you can say which table's `call_id` you mean.

## Task

A snapshot question: on **1 May 2026 at 00:00**, which containers were physically on the terminal?

A container was on the terminal if it had been discharged before that moment and had **not yet left**. A container leaves by truck (`gate-out`) or by ship (`load`, for containers that only change ship here).

Return one row per container with the columns `container` and `discharged` (the discharge timestamp), sorted by `discharged`, then by `container`.

## Setup

```python
import sqlite3
import pandas as pd

con = sqlite3.connect(":memory:")
pd.read_csv("data/terminal_events.csv").to_sql("events", con, index=False)
con.execute("CREATE INDEX idx_events_container ON events (container)")
```

## Starter

```sql
SELECT container, timestamp AS discharged
FROM events
WHERE event = 'discharge'
  AND timestamp < '2026-05-01'
LIMIT 20
```

## Solution

```sql
SELECT d.container, d.timestamp AS discharged
FROM events AS d
WHERE d.event = 'discharge'
  AND d.timestamp < '2026-05-01'
  AND NOT EXISTS (
      SELECT 1
      FROM events AS x
      WHERE x.container = d.container
        AND x.event IN ('gate-out', 'load')
        AND x.timestamp < '2026-05-01'
  )
ORDER BY d.timestamp, d.container
```

## Check

```python
c.frame("result", order=True, rows_msg="Discharged before the moment, and not left before the moment.")
```

## Wrong: departures at any time

```sql
SELECT d.container, d.timestamp AS discharged
FROM events AS d
WHERE d.event = 'discharge' AND d.timestamp < '2026-05-01'
  AND d.container NOT IN (SELECT container FROM events WHERE event IN ('gate-out', 'load'))
ORDER BY d.timestamp, d.container
```

## Wrong: only gate-out counts as leaving

```sql
SELECT d.container, d.timestamp AS discharged
FROM events AS d
WHERE d.event = 'discharge' AND d.timestamp < '2026-05-01'
  AND NOT EXISTS (SELECT 1 FROM events x WHERE x.container = d.container AND x.event = 'gate-out' AND x.timestamp < '2026-05-01')
ORDER BY d.timestamp, d.container
```

## Hints

1. Start from the discharges before the moment. For each, you need to know whether a departure exists *before the same moment*.
2. `NOT EXISTS (SELECT 1 FROM events x WHERE x.container = d.container AND ...)` is true when the inner query finds nothing for this container.
3. The time condition belongs inside the subquery too: every container leaves eventually.

## Explanation

"Is there no matching row?" is an **anti-join**, and SQL has three ways to write it: `NOT EXISTS`, `LEFT JOIN ... WHERE right.key IS NULL`, and `NOT IN (subquery)`. Prefer the first two.

`NOT IN` has a trap: if the subquery returns even one `NULL`, `x NOT IN (...)` is never true, and the result is empty without an error. Here the column has no `NULL`s, but you rarely know that for certain about someone else's data.

One practical note: the setup creates an **index** on `container`. Without it, the subquery would scan all 69,000 events once for every discharged container, and the query takes half a minute instead of a fraction of a second. Run the query with `EXPLAIN QUERY PLAN` in front of it to see that SQLite uses the index.

The first wrong answer forgets that the question is about a moment. Every container in the data left at some point, so without the time condition in the subquery, the result is empty.
