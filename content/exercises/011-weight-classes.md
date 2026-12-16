---
id: 11
title: Weight classes
type: build
lang: sql
week: 3
phase: 1
data: [manifests.csv]
skills: [CASE WHEN, ranges]
minutes: 20
---
## New

`MIN()`, `MAX()`, `AVG()` and `SUM()` summarise a column, per group or over the whole table. `CASE` makes a new value from conditions, like *if ... then ... else*:

```sql
SELECT container,
       declared_gross_kg,
       CASE
         WHEN declared_gross_kg < 10000 THEN 'light'
         WHEN declared_gross_kg < 25000 THEN 'medium'
         ELSE 'heavy'
       END AS weight_class
FROM manifests
```

The first `WHEN` that is true wins, so the order of the conditions matters. You can `GROUP BY` the new column by repeating the `CASE` expression or by its alias (SQLite allows the alias).

## Task

For a report on terminal operations, containers are put in weight classes by their **declared gross weight**:

| class | declared_gross_kg |
| --- | --- |
| `light` | below 10,000 |
| `medium` | 10,000 up to (not including) 20,000 |
| `heavy` | 20,000 up to (not including) 25,000 |
| `very heavy` | 25,000 and more |

Write a query that returns, for each class, the number of containers: columns `weight_class` and `n`, sorted from light to very heavy. Every container must end up in exactly one class.

## Setup

```python
import sqlite3
import pandas as pd

con = sqlite3.connect(":memory:")
pd.read_csv("data/manifests.csv", dtype={"hs_code": str}).to_sql("manifests", con, index=False)
```

## Starter

```sql
SELECT
    CASE
        WHEN declared_gross_kg < 10000 THEN 'light'
    END AS weight_class,
    COUNT(*) AS n
FROM manifests
GROUP BY weight_class
```

## Solution

```sql
SELECT
    CASE
        WHEN declared_gross_kg < 10000 THEN 'light'
        WHEN declared_gross_kg < 20000 THEN 'medium'
        WHEN declared_gross_kg < 25000 THEN 'heavy'
        ELSE 'very heavy'
    END AS weight_class,
    COUNT(*) AS n
FROM manifests
GROUP BY weight_class
ORDER BY MIN(declared_gross_kg)
```

## Check

```python
c.frame("result", order=True, rows_msg="There should be exactly four classes.")
c.ok(int(U["result"]["n"].sum()) == int(S["result"]["n"].sum()), "Every container is in a class.", "The classes do not add up to the number of containers.", "value")
```

## Wrong: BETWEEN with overlapping edges

```sql
SELECT
    CASE
        WHEN declared_gross_kg BETWEEN 0 AND 10000 THEN 'light'
        WHEN declared_gross_kg BETWEEN 10000 AND 20000 THEN 'medium'
        WHEN declared_gross_kg BETWEEN 20000 AND 25000 THEN 'heavy'
        ELSE 'very heavy'
    END AS weight_class,
    COUNT(*) AS n
FROM manifests
GROUP BY weight_class
ORDER BY MIN(declared_gross_kg)
```

## Wrong: alphabetical order

```sql
SELECT
    CASE
        WHEN declared_gross_kg < 10000 THEN 'light'
        WHEN declared_gross_kg < 20000 THEN 'medium'
        WHEN declared_gross_kg < 25000 THEN 'heavy'
        ELSE 'very heavy'
    END AS weight_class,
    COUNT(*) AS n
FROM manifests
GROUP BY weight_class
ORDER BY weight_class
```

## Hints

1. `CASE` checks its `WHEN` conditions from top to bottom and stops at the first that is true.
2. Because of that, the second condition only needs `< 20000`: anything below 10,000 was already caught.
3. To sort from light to heavy, sort on something that grows with the class, such as `MIN(declared_gross_kg)`, or on a second `CASE` that gives each class a number.

## Explanation

`BETWEEN` includes both ends. With `BETWEEN 0 AND 10000` and `BETWEEN 10000 AND 20000`, a container of exactly 10,000 kg fits both, and `CASE` silently gives it the first class. Weights here are rounded to tens of kilograms, so exact boundary values do occur.

Ordered `WHEN ... < limit` clauses make gaps and overlaps impossible: each class starts where the previous one stopped. And `ELSE` guarantees that nothing falls through as `NULL`.
