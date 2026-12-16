---
id: 6
title: Busy days
type: build
lang: python
week: 2
phase: 1
data: [cdr_provider_a.csv]
skills: [groupby, size, idxmax, sort_values]
minutes: 20
---
## Task

Activity that suddenly goes up or down is often the first thing worth a closer look. For target `+31609876972`, count the events **per calendar day**.

Define:

- `per_day`: a DataFrame with the columns `day` (text, `yyyy-mm-dd`) and `n` (the number of events that day), one row per day with at least one event, sorted by `day`;
- `busiest_day`: the day with the most events (text);
- `busiest_n`: the number of events on that day.

## Starter

```python
import pandas as pd

df = pd.read_csv("data/cdr_provider_a.csv", dtype={"target": str, "a_number": str, "b_number": str})
mine = df[df["target"] == "+31609876972"]

per_day = ...
busiest_day = ...
busiest_n = ...
```

## Solution

```python
import pandas as pd

df = pd.read_csv("data/cdr_provider_a.csv", dtype={"target": str, "a_number": str, "b_number": str})
mine = df[df["target"] == "+31609876972"].copy()
mine["day"] = mine["start_local"].str[:10]

per_day = mine.groupby("day").size().reset_index(name="n").sort_values("day")
top = per_day.sort_values(["n", "day"], ascending=[False, True]).iloc[0]
busiest_day = top["day"]
busiest_n = int(top["n"])
print(per_day.describe())
```

## Check

```python
c.frame("per_day", rows_msg="Group by the date only, not by the full timestamp.")
c.value("busiest_day")
c.value("busiest_n")
```

## Wrong: grouped by timestamp

```python
import pandas as pd
df = pd.read_csv("data/cdr_provider_a.csv", dtype=str)
mine = df[df["target"] == "+31609876972"]
per_day = mine.groupby("start_local").size().reset_index(name="n").rename(columns={"start_local": "day"})
busiest_day = per_day.sort_values("n").iloc[-1]["day"]
busiest_n = per_day["n"].max()
```

## Wrong: whole file

```python
import pandas as pd
df = pd.read_csv("data/cdr_provider_a.csv", dtype=str)
df["day"] = df["start_local"].str[:10]
per_day = df.groupby("day").size().reset_index(name="n")
busiest_day = per_day.loc[per_day["n"].idxmax(), "day"]
busiest_n = per_day["n"].max()
```

## Hints

1. Make a column with just the date, then group on it.
2. `groupby("day").size()` counts rows per group; `.reset_index(name="n")` turns the result into a DataFrame with a column `n`.
3. `per_day["n"].idxmax()` gives the row label of the maximum; use it with `.loc`. If two days tie, either is fine for the check as long as `busiest_n` is right; the solution takes the earliest.

## Explanation

Grouping by a timestamp makes almost every row its own group, since few events share the same second. The level you group at decides the question you answer: per second, per day, per week.

`size()` counts rows including empty values; `count()` counts non-empty values per column. For "how many events" `size()` is the safer choice.
