---
id: 16
title: Night owls
type: build
lang: python
week: 4
phase: 2
data: [cdr_provider_a.csv]
skills: [to_datetime, dt.hour, conditions across midnight]
minutes: 20
---
## New

**Text to datetime.** `pd.to_datetime(column)` converts text such as `2026-03-01 05:17:19` into real datetimes, so `.dt.hour` works.

**Two conditions.** Combine them with `&` (and) or `|` (or), with brackets around each part, because Python would otherwise read them in the wrong order:

```python
t = pd.to_datetime(reads["timestamp"])
early = reads[(t.dt.hour >= 5) & (t.dt.hour < 7)]
night = reads[(t.dt.hour >= 23) | (t.dt.hour < 6)]     # night crosses midnight: OR
```

`and` / `or` (the words) do not work on whole columns; use the symbols.

## Task

Phase II starts: from here on, the data is less tidy and the code a little longer.

How much of each target's traffic happens at night? For this exercise, *night* is from 23:00 up to 06:00 (so 23:xx, 00:xx, ..., 05:xx).

Define `result`, a DataFrame with one row per target and the columns `target`, `n_events`, `n_night` and `share_night`, sorted by `share_night` from high to low.

Convert `start_local` to a real datetime with `pd.to_datetime` this time, instead of cutting the text.

## Starter

```python
import pandas as pd

df = pd.read_csv("data/cdr_provider_a.csv", dtype={"target": str, "a_number": str, "b_number": str})
df["start"] = pd.to_datetime(df["start_local"])

result = ...
```

## Solution

```python
import pandas as pd

df = pd.read_csv("data/cdr_provider_a.csv", dtype={"target": str, "a_number": str, "b_number": str})
df["start"] = pd.to_datetime(df["start_local"])
hour = df["start"].dt.hour
df["night"] = (hour >= 23) | (hour < 6)

result = (df.groupby("target")
            .agg(n_events=("night", "size"), n_night=("night", "sum"))
            .reset_index())
result["share_night"] = result["n_night"] / result["n_events"]
result = result.sort_values("share_night", ascending=False)
print(result)
```

## Check

```python
c.frame("result", cols=["target", "n_events", "n_night", "share_night"], tol=1e-4)
```

## Wrong: and instead of or

```python
import pandas as pd
df = pd.read_csv("data/cdr_provider_a.csv", dtype=str)
hour = pd.to_datetime(df["start_local"]).dt.hour
df["night"] = (hour >= 23) & (hour < 6)
result = df.groupby("target").agg(n_events=("night", "size"), n_night=("night", "sum")).reset_index()
result["share_night"] = result["n_night"] / result["n_events"]
```

## Wrong: up to and including 06:00

```python
import pandas as pd
df = pd.read_csv("data/cdr_provider_a.csv", dtype=str)
hour = pd.to_datetime(df["start_local"]).dt.hour
df["night"] = (hour >= 23) | (hour <= 6)
result = df.groupby("target").agg(n_events=("night", "size"), n_night=("night", "sum")).reset_index()
result["share_night"] = result["n_night"] / result["n_events"]
```

## Hints

1. Can an hour be both `>= 23` and `< 6`?
2. A period that crosses midnight is two pieces: late evening *or* early morning. In pandas that is `|`.
3. `hour < 6` includes 05:59 and excludes 06:00; `hour <= 6` would take in the whole hour from 06:00 to 06:59.

## Explanation

Night crosses midnight, so it cannot be written as one range on the hour of the day. `(hour >= 23) & (hour < 6)` is never true, and the share comes out as zero, which looks like a finding (nobody phones at night) instead of a bug. When a result is suspiciously clean, check the condition on a few rows by hand.

The same problem comes back with night shifts that start on one date and end on the next. That one is in week 9.
