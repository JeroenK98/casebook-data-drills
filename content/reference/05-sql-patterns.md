---
title: SQL patterns and traps
topic: SQL
---
**Conditional counts.**

```sql
SUM(CASE WHEN amount_eur >= 9000 AND amount_eur < 10000 THEN 1 ELSE 0 END) AS n_near
```

`COUNT(condition)` counts every row where the condition is not `NULL`, so also the false ones.

**Division.** In SQLite, `9 / 23` is `0`. Write `1.0 * a / b`.

**CTEs for readable queries.**

```sql
WITH boxes AS (SELECT ...), per_box AS (SELECT ... FROM boxes ...)
SELECT ... FROM per_box
```

Check each step by selecting from it alone.

**Window functions.**

```sql
LAG(timestamp) OVER (PARTITION BY device_id ORDER BY timestamp) AS previous
ROW_NUMBER() OVER (PARTITION BY plate ORDER BY timestamp) AS n
SUM(amount) OVER (PARTITION BY iban ORDER BY timestamp) AS running_total
```

**Anti-join.** `WHERE NOT EXISTS (SELECT 1 FROM b WHERE b.key = a.key)`. Avoid `NOT IN` with a column that can be `NULL`: one `NULL` makes the result empty.

**Dates.** SQLite stores dates as text: compare ISO strings (`'2026-04-17 01:00'`), compute with `julianday()` and `strftime()`.

**Speed.** A join on a large table without an index can take minutes in the browser: `CREATE INDEX ix ON t(col)`.

Documentation: [SQLite SELECT](https://www.sqlite.org/lang_select.html), [window functions](https://www.sqlite.org/windowfunctions.html), [date functions](https://www.sqlite.org/lang_datefunc.html).
