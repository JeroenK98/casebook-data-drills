---
title: SQL from zero
topic: start here
---
SQL is the language for asking questions of a database. A database holds **tables**; a query asks for some of its rows and columns, possibly counted or combined. You write the question, and the database works out how to answer it.

## Where the table comes from in this course

Each SQL exercise first builds a small database in memory from a CSV file. You can read that code in the Data tab, under *Prepared before your code runs*:

```python
import sqlite3
import pandas as pd

con = sqlite3.connect(":memory:")                     # an empty database, only in memory
cdr = pd.read_csv("data/cdr_provider_a.csv", dtype={"target": str})   # read the file; numbers as text
cdr.to_sql("cdr", con, index=False)                   # copy it into the database as table `cdr`
```

Then your query runs on `con`, and its result becomes the variable `result`. At work the data is usually already in a database, and you only write the query. The exercise "SQL from Python" shows how to run a query from Python yourself.

## The four basic parts

```sql
SELECT container, origin_country, declared_gross_kg     -- which columns
FROM manifests                                           -- which table
WHERE origin_country = 'EC'                              -- which rows
  AND declared_gross_kg > 25000
ORDER BY declared_gross_kg DESC                          -- sort, highest first
```

- Always in this order: `SELECT`, `FROM`, `WHERE`, `ORDER BY`.
- `SELECT *` gives all columns; `LIMIT 10` only the first ten rows. `SELECT * FROM cdr LIMIT 10` is the first query to run on any table.
- Text between **single** quotes: `'EC'`. Numbers without quotes.
- Conditions: `=`, `<>` (not equal), `<`, `>`, `<=`, `>=`, joined with `AND` and `OR`. Use brackets when you mix them.
- `--` starts a comment.

Build a query step by step: run `SELECT *` with one condition, look, add the next.

## Counting per group

```sql
SELECT origin_country, COUNT(*) AS n, AVG(declared_gross_kg) AS mean_kg
FROM manifests
GROUP BY origin_country
HAVING COUNT(*) >= 100
ORDER BY n DESC
```

- `GROUP BY` makes one result row per value of the column.
- `COUNT(*)` counts rows, `SUM`, `AVG`, `MIN`, `MAX` summarise a column, `COUNT(DISTINCT col)` counts different values.
- `AS n` names the result column.
- `WHERE` filters rows **before** grouping; `HAVING` filters groups **after** it.

## Combining tables

```sql
SELECT m.container, m.call_id, v.vessel
FROM manifests AS m
JOIN vessel_calls AS v ON v.call_id = m.call_id
```

`JOIN ... ON` puts rows of two tables side by side where the condition holds. `LEFT JOIN` keeps every row of the left table, also without a match (the right side is then empty, `NULL`). The letters `m` and `v` are short names for the tables.

## Missing values

An empty value is `NULL`. Test it with `IS NULL` or `IS NOT NULL`; `= NULL` never matches.

## SQLite, the dialect used here

SQLite stores dates as text, such as `'2026-04-17 01:30:00'`. Comparing such texts works; for calculations use `strftime('%H', start_local)` (the hour) and `julianday()` (days as a number). Other databases have their own date functions, but the rest of this page works everywhere.

## Further

- [SQLite: SELECT](https://www.sqlite.org/lang_select.html)
- Reference note *SQL patterns and traps* for what comes later
