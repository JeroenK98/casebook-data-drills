---
id: 24
title: Counted twice
type: fix
lang: python
week: 5
phase: 2
data: [cdr_provider_b.csv]
skills: [duplicated, drop_duplicates]
minutes: 15
---
## Task

A colleague counted the events of target `31605681757` per week of March 2026 (ISO weeks, by the UTC start time) and noticed that weeks 11 and 12 were much busier. They were about to write that activity "almost doubled in mid-March".

Before writing that sentence, check the data. Fix the script so that `per_week` is right (columns `week` and `n`), and define `n_duplicates`: the number of rows in the **whole file** that are exact copies of an earlier row.

## Starter

```python
import pandas as pd

b = pd.read_csv("data/cdr_provider_b.csv", sep=";", dtype=str)
b["start"] = pd.to_datetime(b["START_UTC"], utc=True)

mine = b[(b["TARGET_MSISDN"] == "31605681757") & (b["start"].dt.month == 3)]
per_week = mine.groupby(mine["start"].dt.isocalendar().week).size().reset_index(name="n")
n_duplicates = 0
print(per_week)
```

## Solution

```python
import pandas as pd

b = pd.read_csv("data/cdr_provider_b.csv", sep=";", dtype=str)
n_duplicates = int(b.duplicated().sum())
b = b.drop_duplicates()
b["start"] = pd.to_datetime(b["START_UTC"], utc=True)

mine = b[(b["TARGET_MSISDN"] == "31605681757") & (b["start"].dt.month == 3)]
per_week = mine.groupby(mine["start"].dt.isocalendar().week).size().reset_index(name="n")
print(n_duplicates)
print(per_week)
```

## Check

```python
c.frame("per_week")
c.value("n_duplicates", msg="`duplicated()` marks every repeat of an earlier row.")
```

## Wrong: duplicates on the wrong columns

```python
import pandas as pd
b = pd.read_csv("data/cdr_provider_b.csv", sep=";", dtype=str)
n_duplicates = int(b.duplicated(subset=["A_NR", "B_NR"]).sum())
b = b.drop_duplicates(subset=["A_NR", "B_NR"])
b["start"] = pd.to_datetime(b["START_UTC"], utc=True)
mine = b[(b["TARGET_MSISDN"] == "31605681757") & (b["start"].dt.month == 3)]
per_week = mine.groupby(mine["start"].dt.isocalendar().week).size().reset_index(name="n")
```

## Hints

1. `b.duplicated().sum()` counts rows that are exact repeats of an earlier row.
2. Where are the duplicates? Look at the dates of `b[b.duplicated()]`.
3. Remove them before counting: `b = b.drop_duplicates()`.

## Explanation

The jump in mid-March is not activity, it is a delivery artefact: the provider answered the request for those two weeks twice, and both answers ended up in one file. Overlapping deliveries are common when a request is extended or re-sent.

Exact duplicates are easy to find. The dangerous version is the deduplication itself: `drop_duplicates(subset=["A_NR", "B_NR"])` treats all contacts between two numbers as one event and throws away real data. Decide what makes a row unique (here: every column), and check how many rows you remove and where they are before you remove them.
