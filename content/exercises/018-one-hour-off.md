---
id: 18
title: One hour off
type: fix
lang: python
week: 4
phase: 2
data: [cdr_provider_b.csv]
skills: [tz_localize, tz_convert]
minutes: 15
---
## New

**Text tools.** `.str` gives text methods for a whole column: `.str.replace("+", "", regex=False)`, `.str.strip()`, `.str.upper()`, `.str.zfill(2)`, `.str[:10]`.

**Whole division and remainder.** `//` divides and drops the fraction, `%` gives the remainder:

```python
125 // 60     # 2  (whole minutes)
125 % 60      # 5  (seconds left over)
```

This is a *Fix* exercise: the script runs and looks right. Run it, look at what it produces, and compare with what you would expect before changing anything.

## Task

A colleague needed the number of events per **local** calendar day for target `31605681757` in the week of 23 to 29 March 2026. The script runs, the numbers look reasonable, and they are wrong.

Fix the script so that `per_day` (columns `day` as text `yyyy-mm-dd`, and `n`) is right.

## Starter

```python
import pandas as pd

b = pd.read_csv("data/cdr_provider_b.csv", sep=";", dtype=str)
mine = b[b["TARGET_MSISDN"] == "31605681757"].copy()

t = pd.to_datetime(mine["START_UTC"].str.replace("Z", ""))
mine["local"] = t.dt.tz_localize("Europe/Amsterdam")
mine["day"] = mine["local"].dt.strftime("%Y-%m-%d")

week = mine[(mine["day"] >= "2026-03-23") & (mine["day"] <= "2026-03-29")]
per_day = week.groupby("day").size().reset_index(name="n")
print(per_day)
```

## Solution

```python
import pandas as pd

b = pd.read_csv("data/cdr_provider_b.csv", sep=";", dtype=str)
mine = b[b["TARGET_MSISDN"] == "31605681757"].copy()

t = pd.to_datetime(mine["START_UTC"].str.replace("Z", ""))
mine["local"] = t.dt.tz_localize("UTC").dt.tz_convert("Europe/Amsterdam")
mine["day"] = mine["local"].dt.strftime("%Y-%m-%d")

week = mine[(mine["day"] >= "2026-03-23") & (mine["day"] <= "2026-03-29")]
per_day = week.groupby("day").size().reset_index(name="n")
print(per_day)
```

## Check

```python
c.frame("per_day")
```

## Wrong: UTC dates

```python
import pandas as pd
b = pd.read_csv("data/cdr_provider_b.csv", sep=";", dtype=str)
mine = b[b["TARGET_MSISDN"] == "31605681757"].copy()
mine["day"] = mine["START_UTC"].str[:10]
week = mine[(mine["day"] >= "2026-03-23") & (mine["day"] <= "2026-03-29")]
per_day = week.groupby("day").size().reset_index(name="n")
```

## Hints

1. What does `tz_localize` do: change the moment, or attach a time zone to a clock reading?
2. The strings in `START_UTC` are UTC readings. Which zone should be attached to them?
3. Localise to `"UTC"` first, then convert to `"Europe/Amsterdam"`.

## Explanation

`tz_localize("Europe/Amsterdam")` says "these readings were taken on a Dutch clock". They were not: they were UTC. The moments end up one or two hours *earlier* than they really were, so events just after midnight local time are counted on the previous day.

The rule is short: `tz_localize` for the zone the clock reading was **taken in**, `tz_convert` for the zone you want to **show** it in. Readings from provider B are UTC; readings from provider A are Dutch local time. Get this wrong and the error is never more than two hours, which is exactly why nobody notices.
