---
id: 1
title: A first look at call records
type: build
lang: python
week: 1
phase: 1
data: [cdr_provider_a.csv]
skills: [read_csv, shape, nunique]
minutes: 15
---
## New

Python runs your script from top to bottom. `import pandas as pd` loads **pandas**, the library for tables, under the short name `pd`.

```python
import pandas as pd

cams = pd.read_csv("data/anpr_cameras.csv")   # read a CSV file into a table (a DataFrame)
print(cams.shape)          # (rows, columns)
print(cams.head())         # the first five rows
len(cams)                  # number of rows
cams["road_to"]            # one column, by its name in quotes
cams["road_to"].nunique()  # how many different values in that column
```

Text columns have a `.str` part with text tools. `.str[:10]` takes the first ten characters of every value: for a time like `2026-01-01 06:01:27` that is the date. Comparing a column with a value gives True/False per row, and `.sum()` counts the Trues:

```python
(cams["road_to"] == "J_PORT").sum()            # how many cameras face the port
```

`n_rows = ...` gives a result a name; the checker looks for these names. More in [Python and pandas from zero](#/reference/00a-python-from-zero).

## Task

Provider A has delivered the call records of the numbers that were requested from it. Before doing anything else, an analyst gets a feel for the size and shape of a delivery.

The file is at `data/cdr_provider_a.csv`. Look at its [codebook](#/data/cdr_provider_a) first.

Load it with pandas and define three variables:

- `n_rows`: the number of rows in the file;
- `n_targets`: the number of different requested numbers (column `target`);
- `n_first_day`: the number of rows on the first calendar day in the data.

Use `print` as much as you like along the way: `df.head()`, `df.dtypes`, `df.shape`.

## Starter

```python
import pandas as pd

df = pd.read_csv("data/cdr_provider_a.csv")

n_rows = ...
n_targets = ...
n_first_day = ...
```

## Solution

```python
import pandas as pd

df = pd.read_csv("data/cdr_provider_a.csv")
print(df.shape)
print(df.dtypes)

n_rows = len(df)
n_targets = df["target"].nunique()

first_day = df["start_local"].str[:10].min()
n_first_day = (df["start_local"].str[:10] == first_day).sum()
```

## Check

```python
c.value("n_rows")
c.value("n_targets", msg="Count distinct values, not rows.")
c.value("n_first_day", msg="Take the date part of `start_local` and count the rows on the earliest date.")
```

## Wrong: counting rows as targets

```python
import pandas as pd
df = pd.read_csv("data/cdr_provider_a.csv")
n_rows = len(df)
n_targets = df["target"].count()
n_first_day = (df["start_local"].str[:10] == "2026-01-01").sum()
```

## Wrong: columns instead of rows

```python
import pandas as pd
df = pd.read_csv("data/cdr_provider_a.csv")
n_rows = df.shape[1]
n_targets = df["target"].nunique()
n_first_day = (df["start_local"].str[:10] == df["start_local"].str[:10].min()).sum()
```

## Hints

1. `len(df)` or `df.shape[0]` gives the number of rows.
2. `count()` counts non-empty values; `nunique()` counts different values.
3. `start_local` is text like `2026-01-01 06:01:27`. Its first ten characters are the date: `df["start_local"].str[:10]`.

## Explanation

`count()` and `nunique()` answer different questions. `count()` tells you how many rows have a value; `nunique()` how many different values there are. A delivery of 5,000 rows can be about only a handful of numbers.

For the first day it is enough to cut the date out of the text, because ISO dates (`yyyy-mm-dd`) sort correctly as text. That trick does not work for `dd-mm-yyyy`, which you will meet later.
