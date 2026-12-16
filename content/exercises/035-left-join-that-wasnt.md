---
id: 35
title: The left join that wasn't
type: fix
lang: sql
week: 7
phase: 3
data: [manifests.csv, gate_transactions.csv]
skills: [conditions in ON vs WHERE, LEFT JOIN]
minutes: 20
---
## New

**Joins in SQL.**

```sql
SELECT m.container, m.vessel, v.ata
FROM manifests AS m
LEFT JOIN vessel_calls AS v ON v.call_id = m.call_id
```

`JOIN` (inner) keeps only rows with a match on both sides. `LEFT JOIN` keeps every row of the left table; where nothing matches, the right columns are `NULL`. Where you put a condition on the right-hand table (in `ON` or in `WHERE`) changes the result: that is what this exercise is about.

## Task

For the reefers from Ecuador (`origin_country = 'EC'`, `container_type = '45R1'`) of the vessel call `C26001`, a colleague wanted a list of every container and, **if** it was collected by truck within the first five days of 2026, the gate time and plate. Containers not collected in that window should still be in the list, with empty gate columns.

The query below loses those containers. Fix it. Keep the columns `container`, `gate_time` and `truck_plate`, sorted by `container`.

## Setup

```python
import sqlite3
import pandas as pd

con = sqlite3.connect(":memory:")
pd.read_csv("data/manifests.csv", dtype={"hs_code": str}).to_sql("manifests", con, index=False)
pd.read_csv("data/gate_transactions.csv").to_sql("gate", con, index=False)
```

## Starter

```sql
SELECT m.container, g.gate_time, g.truck_plate
FROM manifests AS m
LEFT JOIN gate AS g
       ON g.container = m.container
WHERE m.call_id = 'C26001'
  AND m.origin_country = 'EC'
  AND m.container_type = '45R1'
  AND g.gate_time < '2026-01-06'
ORDER BY m.container
```

## Solution

```sql
SELECT m.container, g.gate_time, g.truck_plate
FROM manifests AS m
LEFT JOIN gate AS g
       ON g.container = m.container
      AND g.gate_time < '2026-01-06'
WHERE m.call_id = 'C26001'
  AND m.origin_country = 'EC'
  AND m.container_type = '45R1'
ORDER BY m.container
```

## Check

```python
c.frame("result", order=True, rows_msg="Every Ecuadorian reefer of this call should be in the list.")
```

## Wrong: condition on the wrong table

```sql
SELECT m.container, g.gate_time, g.truck_plate
FROM manifests AS m
LEFT JOIN gate AS g ON g.container = m.container
WHERE m.call_id = 'C26001' AND m.origin_country = 'EC' AND m.container_type = '45R1'
ORDER BY m.container
```

## Hints

1. For a container without a gate row in the window, what is `g.gate_time` after the left join? And what is `NULL < '2026-01-06'`?
2. `WHERE` filters the joined result. A condition on the right-hand table in `WHERE` throws out exactly the rows the left join was meant to keep.
3. Move the condition on `g` into the `ON` clause.

## Explanation

In a `LEFT JOIN`, a condition in `ON` decides **which right-hand rows are attached**; a condition in `WHERE` decides **which result rows are kept**. A row without a match has `NULL` in all right-hand columns, and any comparison with `NULL` is not true, so a `WHERE` condition on the right-hand table silently turns the left join into an inner join.

The fix is not "remove the condition": the first wrong answer shows gate times from later in January too. The condition belongs in the join.

The same distinction exists in pandas: filter the right-hand frame *before* the merge, not the result after it.
