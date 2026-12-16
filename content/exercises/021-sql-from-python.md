---
id: 21
title: SQL from Python
type: build
lang: python
week: 4
phase: 2
data: [manifests.csv]
skills: [sqlite3, to_sql, read_sql_query, moving between SQL and pandas]
minutes: 25
---
## New

Until now, every SQL exercise built the database for you. Here you do it yourself, and you get the result of a query back as a pandas table.

```python
import sqlite3
import pandas as pd

con = sqlite3.connect(":memory:")            # an empty database that lives in memory
cams = pd.read_csv("data/anpr_cameras.csv")  # any table
cams.to_sql("cameras", con, index=False)     # becomes table `cameras`; index=False: no row-number column

q = "SELECT road_to, COUNT(*) AS n FROM cameras GROUP BY road_to"
per_road = pd.read_sql_query(q, con)         # the answer, as a DataFrame
```

From there you continue in pandas as usual. At work, `con` would be a connection to the organisation's database instead of `":memory:"`, made with that database's own Python package; `read_sql_query` works the same way. See [SQL from zero](#/reference/00b-sql-from-zero).

## Task

Build the database yourself and move between SQL and pandas.

1. Make an in-memory SQLite database `con` and put `data/manifests.csv` into it as a table called `manifests` (without the pandas row numbers).
2. With `pd.read_sql_query`, define `per_country`: the number of manifest rows per `origin_country`, columns `origin_country` and `n`, sorted by `n` from high to low, then by `origin_country`. Do the counting and sorting **in SQL**.
3. In pandas, from `per_country`, define `share_ec`: the share of all manifest rows that come from Ecuador (`EC`), rounded to 4 decimals.

## Starter

```python
import sqlite3

import pandas as pd

con = ...

per_country = ...
share_ec = ...
```

## Solution

```python
import sqlite3

import pandas as pd

con = sqlite3.connect(":memory:")
man = pd.read_csv("data/manifests.csv", dtype=str)
man.to_sql("manifests", con, index=False)

per_country = pd.read_sql_query("""
    SELECT origin_country, COUNT(*) AS n
    FROM manifests
    GROUP BY origin_country
    ORDER BY n DESC, origin_country
""", con)

ec = per_country.loc[per_country["origin_country"] == "EC", "n"].iloc[0]
share_ec = round(ec / per_country["n"].sum(), 4)
print(per_country.head())
print(share_ec)
```

## Check

```python
import sqlite3 as _sq
c.ok(isinstance(U.get("con"), _sq.Connection), "`con` is a SQLite connection.", "`con` should be made with `sqlite3.connect(...)`.", "type")
try:
    _t = pd.read_sql_query("SELECT * FROM manifests LIMIT 1", U["con"]).columns.tolist()
    c.ok("index" not in _t and "origin_country" in _t, "Table `manifests` is in the database, without a row-number column.",
         "Table `manifests` has an extra column `index`: use `to_sql(..., index=False)`.", "value")
except Exception as _e:
    c.fail(f"`con` has no table `manifests` ({_e}).", "value")
c.frame("per_country", order=True)
c.value("share_ec", tol=1e-4)
```

## Wrong: share of the largest country

```python
import sqlite3
import pandas as pd
con = sqlite3.connect(":memory:")
pd.read_csv("data/manifests.csv", dtype=str).to_sql("manifests", con, index=False)
per_country = pd.read_sql_query("SELECT origin_country, COUNT(*) AS n FROM manifests GROUP BY origin_country ORDER BY n DESC, origin_country", con)
share_ec = round(per_country["n"].iloc[0] / per_country["n"].sum(), 4)
```

## Wrong: not sorted in SQL

```python
import sqlite3
import pandas as pd
con = sqlite3.connect(":memory:")
pd.read_csv("data/manifests.csv", dtype=str).to_sql("manifests", con, index=False)
per_country = pd.read_sql_query("SELECT origin_country, COUNT(*) AS n FROM manifests GROUP BY origin_country", con)
share_ec = round(per_country.loc[per_country["origin_country"] == "EC", "n"].iloc[0] / per_country["n"].sum(), 4)
```

## Hints

1. Three lines make the database: `sqlite3.connect(":memory:")`, `pd.read_csv(...)`, `.to_sql("manifests", con, index=False)`.
2. Write the query as a text in triple quotes and pass it with the connection: `pd.read_sql_query(query, con)`.
3. Ecuador is not necessarily the first row. Select its row by value.

## Explanation

This is the round trip you will make most often at work: SQL to select and summarise in the database, where the data lives, and pandas for everything after. Databases are good at filtering, joining and counting large tables; pandas is better at reshaping, plotting and checking.

`ORDER BY` belongs in the query when the order matters: without it, a database may return rows in any order, and the same query can come back differently another day. Here Ecuador is the second-largest origin, which is why the first wrong answer gives China's share instead.
