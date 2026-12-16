---
id: 13
title: Busy machines
type: fix
lang: sql
week: 3
phase: 1
data: [terminal_events.csv]
skills: [COUNT DISTINCT, LIKE]
minutes: 15
---
## New

`LIKE` matches text against a pattern: `%` stands for any run of characters (also none), `_` for exactly one.

```sql
SELECT * FROM manifests WHERE goods_description LIKE '%banana%'   -- contains "banana"
SELECT * FROM manifests WHERE container LIKE 'KZRU%'              -- starts with KZRU
```

In SQLite `LIKE` ignores the case of letters A to Z. Watch out with short patterns: `'%cs%'` also matches words that merely contain those letters.

## Task

The terminal's maintenance team asks: *how many different containers did each straddle carrier handle in April 2026?* Straddle carriers are the equipment whose code starts with `SC`. Handling means an event of type `stack` or `stack move`.

The query below runs and looks reasonable. Fix it so it answers the question. Keep the columns `equipment` and `n_containers`, sorted by `n_containers` from high to low, then by `equipment`.

## Setup

```python
import sqlite3
import pandas as pd

con = sqlite3.connect(":memory:")
pd.read_csv("data/terminal_events.csv").to_sql("events", con, index=False)
```

## Starter

```sql
SELECT equipment, COUNT(*) AS n_containers
FROM events
WHERE equipment LIKE 'SC%'
  AND event IN ('stack', 'stack move')
  AND timestamp >= '2026-04-01' AND timestamp < '2026-05-01'
GROUP BY equipment
ORDER BY n_containers DESC, equipment
```

## Solution

```sql
SELECT equipment, COUNT(DISTINCT container) AS n_containers
FROM events
WHERE equipment LIKE 'SC%'
  AND event IN ('stack', 'stack move')
  AND timestamp >= '2026-04-01' AND timestamp < '2026-05-01'
GROUP BY equipment
ORDER BY n_containers DESC, equipment
```

## Check

```python
c.frame("result", order=True)
```

## Wrong: all equipment

```sql
SELECT equipment, COUNT(DISTINCT container) AS n_containers
FROM events
WHERE event IN ('stack', 'stack move')
  AND timestamp >= '2026-04-01' AND timestamp < '2026-05-01'
GROUP BY equipment
ORDER BY n_containers DESC, equipment
```

## Hints

1. What does one row of `events` stand for: a container, or something that happened to a container?
2. A straddle carrier can move the same container more than once.
3. `COUNT(DISTINCT container)`.

## Explanation

The table has one row per *event*. A container that is stacked and then moved twice gives three rows for the same machine. `COUNT(*)` answers "how many moves", which is a fine question, but not the one that was asked.

When you write a count, say out loud what one unit is. If the answer is not "one row", you need `DISTINCT` or a different table.
