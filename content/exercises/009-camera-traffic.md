---
id: 9
title: Camera traffic by the hour
type: build
lang: python
week: 2
phase: 1
data: [anpr_reads.csv]
skills: [to_datetime, dt.hour, groupby on two keys]
minutes: 25
---
## New

**Real dates and times.** `parse_dates=["timestamp"]` reads a column as datetimes instead of text. Then `.dt` gives the parts:

```python
reads = pd.read_csv("data/anpr_reads.csv", parse_dates=["timestamp"])
reads["timestamp"].dt.hour        # 0-23
reads["timestamp"].dt.date        # the calendar day
reads["timestamp"].dt.dayofweek   # Monday = 0
```

**Grouping on two columns** gives one row per combination: `reads.groupby(["camera_id", "lane"]).size()`.

**Keeping the first row per group.** Sort so the row you want comes first, then `drop_duplicates("camera_id")` keeps the first row of each camera and drops the rest. `reset_index(drop=True)` renumbers the rows 0, 1, 2, ...

## Task

To judge whether a car passing a camera at 03:00 is unusual, you first need to know how busy that camera normally is at that hour.

Using all ANPR reads, find for **each camera** the hour of the day (0–23) with the most reads.

Define `result`, a DataFrame with one row per camera and the columns `camera_id`, `hour` and `n` (the number of reads in that hour, over the whole period). If a camera has two hours with the same count, take the earlier hour.

## Starter

```python
import pandas as pd

reads = pd.read_csv("data/anpr_reads.csv", parse_dates=["timestamp"])
print(reads.head())

result = ...
```

## Solution

```python
import pandas as pd

reads = pd.read_csv("data/anpr_reads.csv", parse_dates=["timestamp"])
reads["hour"] = reads["timestamp"].dt.hour

counts = reads.groupby(["camera_id", "hour"]).size().reset_index(name="n")
counts = counts.sort_values(["camera_id", "n", "hour"], ascending=[True, False, True])
result = counts.drop_duplicates("camera_id").reset_index(drop=True)
print(result)
```

## Check

```python
c.frame("result", cols=["camera_id", "hour", "n"], rows_msg="One row per camera.")
```

## Wrong: busiest hour overall

```python
import pandas as pd
reads = pd.read_csv("data/anpr_reads.csv", parse_dates=["timestamp"])
reads["hour"] = reads["timestamp"].dt.hour
busiest = reads["hour"].value_counts().idxmax()
result = reads[reads["hour"] == busiest].groupby("camera_id").size().reset_index(name="n")
result["hour"] = busiest
```

## Wrong: maximum of each column separately

```python
import pandas as pd
reads = pd.read_csv("data/anpr_reads.csv", parse_dates=["timestamp"])
reads["hour"] = reads["timestamp"].dt.hour
counts = reads.groupby(["camera_id", "hour"]).size().reset_index(name="n")
result = counts.groupby("camera_id")[["hour", "n"]].max().reset_index()
```

## Hints

1. `parse_dates=["timestamp"]` makes the column a datetime, so `.dt.hour` works.
2. Count per camera *and* hour first: `groupby(["camera_id", "hour"]).size()`.
3. Then keep, per camera, the row with the highest `n`: sort and use `drop_duplicates("camera_id")`, or use `idxmax` inside a groupby.

## Explanation

The second wrong answer is a classic: `groupby("camera_id")[["hour", "n"]].max()` takes the maximum of each column **separately**. You get the highest count and the latest hour, which usually do not belong to the same row.

To keep whole rows, sort so that the row you want comes first in each group and then drop the duplicates. Another way is `counts.loc[counts.groupby("camera_id")["n"].idxmax()]`, which picks the label of the maximum per group.
