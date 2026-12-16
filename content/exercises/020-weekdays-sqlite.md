---
id: 20
title: Weekdays in SQLite
type: build
lang: sql
week: 4
phase: 2
data: [cdr_provider_a.csv]
skills: [strftime, CASE, date functions]
minutes: 20
---
## New

SQLite stores times as text. `strftime(format, time)` takes parts out of it:

```sql
SELECT strftime('%H', start_local) AS hour,     -- '00' to '23', as text
       strftime('%w', start_local) AS weekday   -- '0' to '6', as text
FROM cdr
```

`CAST(x AS INTEGER)` turns such text into a number, so you can compare and sort it as a number: `CAST(strftime('%H', start_local) AS INTEGER) >= 23`. Check in the [SQLite documentation](https://www.sqlite.org/lang_datefunc.html) which day `%w` starts with.

## Task

Is a number used differently at weekends? SQLite has no date type, but its `strftime` function works on ISO text dates.

For all events in table `cdr`, count the events per **day of the week**. Return the columns `weekday` (the English name: `Monday` ... `Sunday`) and `n`, sorted from Monday to Sunday.

## Setup

```python
import sqlite3
import pandas as pd

con = sqlite3.connect(":memory:")
cdr = pd.read_csv("data/cdr_provider_a.csv", dtype={"target": str, "a_number": str, "b_number": str, "imei": str, "imsi": str})
cdr.to_sql("cdr", con, index=False)
```

## Starter

```sql
SELECT strftime('%w', start_local) AS dow, COUNT(*) AS n
FROM cdr
GROUP BY dow
```

## Solution

```sql
SELECT
    CASE strftime('%w', start_local)
        WHEN '1' THEN 'Monday' WHEN '2' THEN 'Tuesday' WHEN '3' THEN 'Wednesday'
        WHEN '4' THEN 'Thursday' WHEN '5' THEN 'Friday' WHEN '6' THEN 'Saturday'
        WHEN '0' THEN 'Sunday'
    END AS weekday,
    COUNT(*) AS n
FROM cdr
GROUP BY strftime('%w', start_local)
ORDER BY (CAST(strftime('%w', start_local) AS INTEGER) + 6) % 7
```

## Check

```python
c.frame("result", order=True, rows_msg="Seven rows, Monday first.")
```

## Wrong: week starting on Sunday

```sql
SELECT
    CASE strftime('%w', start_local)
        WHEN '0' THEN 'Monday' WHEN '1' THEN 'Tuesday' WHEN '2' THEN 'Wednesday'
        WHEN '3' THEN 'Thursday' WHEN '4' THEN 'Friday' WHEN '5' THEN 'Saturday'
        WHEN '6' THEN 'Sunday'
    END AS weekday,
    COUNT(*) AS n
FROM cdr
GROUP BY strftime('%w', start_local)
ORDER BY strftime('%w', start_local)
```

## Wrong: sorted as text

```sql
SELECT
    CASE strftime('%w', start_local)
        WHEN '1' THEN 'Monday' WHEN '2' THEN 'Tuesday' WHEN '3' THEN 'Wednesday'
        WHEN '4' THEN 'Thursday' WHEN '5' THEN 'Friday' WHEN '6' THEN 'Saturday'
        WHEN '0' THEN 'Sunday'
    END AS weekday,
    COUNT(*) AS n
FROM cdr
GROUP BY weekday
ORDER BY weekday
```

## Hints

1. Run the starter and look at what `strftime('%w', ...)` returns. Check one date you know: 1 January 2026 was a Thursday.
2. `%w` is `0` for Sunday, `1` for Monday, up to `6` for Saturday. It returns text.
3. To sort Monday first, turn the number into Monday = 0 ... Sunday = 6: `(CAST(... AS INTEGER) + 6) % 7`.

## Explanation

Conventions for the first day of the week differ: SQLite's `%w` and many American systems start on Sunday; ISO 8601 and pandas' `dt.dayofweek` start on Monday (as 0). Never assume: test with a date whose weekday you know.

Also note that the result of `strftime` is text, so sorting it sorts text. For seven single digits that happens to work, but `'10'` sorts before `'9'`; `CAST` when you sort on numbers.
