---
id: 7
title: Where the boxes come from
type: build
lang: sql
week: 2
phase: 1
data: [manifests.csv]
skills: [GROUP BY two columns, HAVING, COUNT DISTINCT]
minutes: 20
---
## New

`COUNT(DISTINCT col)` counts *different* values, where `COUNT(*)` counts rows. `SELECT DISTINCT` removes duplicate result rows.

```sql
SELECT shipper,
       COUNT(*)                        AS n_rows,
       COUNT(DISTINCT container)       AS n_containers,
       COUNT(DISTINCT origin_country)  AS n_countries
FROM manifests
GROUP BY shipper
```

One container can appear on several rows (several voyages), so the two counts differ. Which one answers the question is the whole exercise.

## Task

A port analyst wants an overview of imports by origin and container type. Using the `manifests` table, count the **containers** per `origin_country` and `container_type`.

Keep only combinations with at least 400 containers. Return `origin_country`, `container_type` and `n_containers`, largest first.

Each row of the manifest is one container, but one bill of lading can cover several containers. Count what the question asks for.

## Setup

```python
import sqlite3
import pandas as pd

con = sqlite3.connect(":memory:")
pd.read_csv("data/manifests.csv", dtype={"hs_code": str}).to_sql("manifests", con, index=False)
```

## Starter

```sql
SELECT origin_country, container_type
FROM manifests
LIMIT 10
```

## Solution

```sql
SELECT origin_country, container_type, COUNT(DISTINCT container) AS n_containers
FROM manifests
GROUP BY origin_country, container_type
HAVING COUNT(DISTINCT container) >= 400
ORDER BY n_containers DESC
```

## Check

```python
c.frame("result")
```

## Wrong: counting bills

```sql
SELECT origin_country, container_type, COUNT(DISTINCT bill_of_lading) AS n_containers
FROM manifests
GROUP BY origin_country, container_type
HAVING COUNT(DISTINCT bill_of_lading) >= 400
ORDER BY n_containers DESC
```

## Wrong: grouped by country only

```sql
SELECT origin_country, MIN(container_type) AS container_type, COUNT(*) AS n_containers
FROM manifests
GROUP BY origin_country
HAVING COUNT(*) >= 400
ORDER BY n_containers DESC
```

## Hints

1. Every column in `SELECT` that is not an aggregate must also be in `GROUP BY`.
2. `COUNT(*)` and `COUNT(DISTINCT container)` give the same number here, because each container appears once. Which would you trust if you were not sure?
3. `HAVING COUNT(DISTINCT container) >= 400`.

## Explanation

The unit of counting is the most common silent error in reporting. A bill of lading is a transport document; it can cover one container or ten. "Shipments", "bills", "containers" and "rows" are four different counts that can easily end up under the same heading in a report.

`COUNT(DISTINCT container)` states your intention in the query itself. If someone later joins another table onto `manifests` and rows multiply, the distinct count stays right where `COUNT(*)` would not.
