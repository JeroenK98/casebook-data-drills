---
id: 40
title: A query with parameters
type: build
lang: python
week: 8
phase: 3
data: [cdr_provider_a.csv]
skills: [functions around SQL, query parameters, quoting]
minutes: 30
---
## New

When a query depends on a value (a number, a date), do not paste the value into the query text. Put a `?` where the value goes and pass the values separately:

```python
q = "SELECT * FROM cameras WHERE road_to = ? AND lat > ?"
north = pd.read_sql_query(q, con, params=("J_PORT", 52.15))
```

The database then treats each value as a value, whatever characters it contains. Building the text yourself, as in `f"... WHERE road_to = '{road}'"`, breaks on the first value with a quote in it (a street like `'t Hoofd`, a name like `D'Souza`) and lets a value change the meaning of the query.

A **function** (`def`) wraps the query so you, or a colleague, can run it again with other values. See [Python and pandas from zero](#/reference/00a-python-from-zero).

## Task

The setup has built the database `con` with provider A's records in table `cdr`, as in the SQL exercises. Write a function

```python
calls_of(con, number, day)
```

that returns the **voice and sms** events of target `number` on `day` (text `yyyy-mm-dd`), with the columns `start_local`, `a_number`, `b_number`, `event_type` and `duration_s`, sorted by `start_local`. Use a query with `?` parameters, run with `pd.read_sql_query`. Give the function a docstring.

Then define `busy`: the result of `calls_of(con, "+31600712569", "2026-03-12")`.

## Setup

```python
import sqlite3
import pandas as pd

con = sqlite3.connect(":memory:")
cdr = pd.read_csv("data/cdr_provider_a.csv", dtype={"target": str, "a_number": str, "b_number": str, "imei": str, "imsi": str})
cdr.to_sql("cdr", con, index=False)
```

## Starter

```python
import pandas as pd


def calls_of(con, number, day):
    """..."""
    query = """
        SELECT ...
        FROM cdr
        WHERE ...
    """
    return pd.read_sql_query(query, con, params=(...))


busy = calls_of(con, "+31600712569", "2026-03-12")
print(busy)
```

## Solution

```python
import pandas as pd


def calls_of(con, number, day):
    """Voice and sms events of one target on one day (day as 'yyyy-mm-dd'), sorted by time."""
    query = """
        SELECT start_local, a_number, b_number, event_type, duration_s
        FROM cdr
        WHERE target = ?
          AND substr(start_local, 1, 10) = ?
          AND event_type IN ('voice', 'sms')
        ORDER BY start_local
    """
    return pd.read_sql_query(query, con, params=(number, day))


busy = calls_of(con, "+31600712569", "2026-03-12")
print(busy)
```

## Check

```python
f = U.get("calls_of")
c.ok(callable(f), "`calls_of` is a function.", "Define a function `calls_of(con, number, day)`.", "type")
c.ok(callable(f) and len((f.__doc__ or "").strip(" .")) > 10, "`calls_of` has a docstring.", "Give `calls_of` a docstring.", "doc")
c.frame("busy", order=True)
if callable(f):
    for label, args in (("calls_of(con, '+31609876972', '2026-04-17')", ("+31609876972", "2026-04-17")),
                        ("calls_of(con, \"+31' OR '1'='1\", '2026-03-12')", ("+31' OR '1'='1", "2026-03-12"))):
        try:
            U[label] = f(S["con"], *args)
            S[label] = S["calls_of"](S["con"], *args)
            c.frame(label, order=True, rows_msg="Pass the values as parameters (`?`), not inside the query text.")
        except Exception as e:
            c.fail(f"`{label}` raised {type(e).__name__}: {e}. Pass the values as parameters (`?`).", "error")
```

## Wrong: values pasted into the query

```python
import pandas as pd
def calls_of(con, number, day):
    """Voice and sms events of one target on one day."""
    q = f"""SELECT start_local, a_number, b_number, event_type, duration_s FROM cdr
            WHERE target = '{number}' AND substr(start_local, 1, 10) = '{day}' AND event_type IN ('voice', 'sms')
            ORDER BY start_local"""
    return pd.read_sql_query(q, con)
busy = calls_of(con, "+31600712569", "2026-03-12")
```

## Wrong: data sessions included

```python
import pandas as pd
def calls_of(con, number, day):
    """Events of one target on one day."""
    q = """SELECT start_local, a_number, b_number, event_type, duration_s FROM cdr
           WHERE target = ? AND substr(start_local, 1, 10) = ? ORDER BY start_local"""
    return pd.read_sql_query(q, con, params=(number, day))
busy = calls_of(con, "+31600712569", "2026-03-12")
```

## Hints

1. Start from a query that works for one fixed number and day. Then replace the two values by `?` and pass `params=(number, day)`, in the same order as the `?`s.
2. `start_local` is text like `2026-03-12 08:15:00`; its first ten characters are the date: `substr(start_local, 1, 10)`.
3. `event_type IN ('voice', 'sms')` keeps two values.

## Explanation

The checks call your function with a "number" that contains quotes: `+31' OR '1'='1`. With parameters, the database looks for a target with exactly that text and finds nothing, as it should. With the values pasted into the text, the quotes end the string early, and `OR '1'='1'` turns the condition into "every row of that day". In this course that only gives a wrong table; against a real database, the same mistake is how data leaks or gets deleted. This is called *SQL injection*.

Parameters also solve the everyday problem: names and addresses with apostrophes are common in Dutch (`'s-Hertogenbosch`), and a query built from text breaks on them.

A small function with a docstring is the unit you can hand to a colleague. "Case C, day 3" asks for a larger one.
