---
id: 17
title: A provider that lives in UTC
type: build
lang: python
week: 4
phase: 2
data: [cdr_provider_b.csv]
skills: [read_csv sep, UTC timestamps, tz_convert]
minutes: 25
---
## New

**Time zones.** A datetime without a zone is *naive*: pandas does not know whether 08:00 is UTC or Dutch time. `tz_localize` says which zone the clock times are in; `tz_convert` translates them to another zone:

```python
t = pd.to_datetime(df["START_UTC"])
t = t.dt.tz_localize("UTC").dt.tz_convert("Europe/Amsterdam")
t.dt.hour          # now the local hour
```

The Netherlands is UTC+1 in winter and UTC+2 in summer; the conversion knows on which date the clocks change. Also new here: `read_csv(..., sep=";")` for files separated by semicolons. See the reference note on dates and time zones.

## Task

Provider B delivers its records in its own format: separated by semicolons, with times in UTC (look at the [codebook](#/data/cdr_provider_b)).

People live in local time. Load the file, convert `START_UTC` to Dutch local time (`Europe/Amsterdam`), and count the events per **local** hour of the day for target `31605681757` (written without the plus in this file).

Define `per_hour`: a DataFrame with the columns `hour` (0–23) and `n`, one row per hour that has events, sorted by `hour`.

## Starter

```python
import pandas as pd

b = pd.read_csv("data/cdr_provider_b.csv", sep=";", dtype=str)
print(b.head())

per_hour = ...
```

## Solution

```python
import pandas as pd

b = pd.read_csv("data/cdr_provider_b.csv", sep=";", dtype=str)
b["start_utc"] = pd.to_datetime(b["START_UTC"], utc=True)
b["start_local"] = b["start_utc"].dt.tz_convert("Europe/Amsterdam")

mine = b[b["TARGET_MSISDN"] == "31605681757"]
per_hour = (mine.groupby(mine["start_local"].dt.hour).size()
                .rename_axis("hour").reset_index(name="n"))
print(per_hour)
```

## Check

```python
c.frame("per_hour", order=False, rows_msg="One row per hour that has events.")
```

## Wrong: UTC hours

```python
import pandas as pd
b = pd.read_csv("data/cdr_provider_b.csv", sep=";", dtype=str)
mine = b[b["TARGET_MSISDN"] == "31605681757"]
t = pd.to_datetime(mine["START_UTC"])
per_hour = mine.groupby(t.dt.hour).size().rename_axis("hour").reset_index(name="n")
```

## Wrong: a fixed one hour

```python
import pandas as pd
b = pd.read_csv("data/cdr_provider_b.csv", sep=";", dtype=str)
mine = b[b["TARGET_MSISDN"] == "31605681757"]
t = pd.to_datetime(mine["START_UTC"].str.replace("Z", "")) + pd.Timedelta(hours=1)
per_hour = mine.groupby(t.dt.hour).size().rename_axis("hour").reset_index(name="n")
```

## Hints

1. `pd.read_csv(..., sep=";")` reads semicolon-separated files.
2. `pd.to_datetime(col, utc=True)` gives timestamps that *know* they are UTC. `.dt.tz_convert("Europe/Amsterdam")` then shows the same moments on a Dutch clock.
3. Group on `.dt.hour` of the local time and name the result: `.rename_axis("hour").reset_index(name="n")`.

## Explanation

The Netherlands is one hour ahead of UTC in winter and two hours in summer (from 29 March 2026). Adding a fixed hour is right for January and wrong for June, which is why the second wrong answer is close but not right.

A timestamp with a time zone (*aware*) is a moment in time; converting it to another zone changes how it is written, not the moment. A timestamp without a zone (*naive*) is just a clock reading, and pandas cannot know which clock. Keep everything aware until the very end, or convert everything to one zone as soon as you load it.
