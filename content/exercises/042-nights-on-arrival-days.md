---
id: 42
title: Night shifts on arrival days
type: build
lang: python
week: 9
phase: 3
data: [roster_changes.csv, vessel_calls.csv]
skills: [joining on dates, isin, base rates]
minutes: 30
---
## Task

A tip says that someone at the container terminal VCT arranges to work nights when vessels from the west coast of South America (service `WCSA`) arrive. Rosters can test that.

1. Make the set of **arrival days**: the dates (from `ata`) on which a `WCSA` vessel arrived at terminal `VCT`.
2. Take all roster changes **to** a night shift (`new_shift == "N"`). Define `per_person`: one row per person with at least one such change, with the columns `personnel_no`, `n_night_changes`, `n_on_arrival_day` (changes whose `date` is an arrival day) and `n_same_day` (changes requested on the day of the shift itself), sorted by `n_on_arrival_day` and `n_night_changes` from high to low, then by `personnel_no`.
3. Define the base rates: `share_days`: the share of days in the roster period (29 December 2025 up to and including 28 June 2026) that were arrival days; and `share_others`: the share of night changes **of everyone except the person at the top of your table** that fell on an arrival day.

## Starter

```python
import pandas as pd

changes = pd.read_csv("data/roster_changes.csv", dtype=str)
calls = pd.read_csv("data/vessel_calls.csv", dtype=str)

per_person = ...
share_days = ...
share_others = ...
```

## Solution

```python
import pandas as pd

changes = pd.read_csv("data/roster_changes.csv", dtype=str)
calls = pd.read_csv("data/vessel_calls.csv", dtype=str)

wcsa = calls[(calls["service"] == "WCSA") & (calls["terminal"] == "VCT")]
arrival_days = set(wcsa["ata"].str[:10])

nights = changes[changes["new_shift"] == "N"].copy()
nights["on_arrival"] = nights["date"].isin(arrival_days)
nights["same_day"] = nights["requested_at"].str[:10] == nights["date"]

per_person = (nights.groupby("personnel_no")
                    .agg(n_night_changes=("date", "size"),
                         n_on_arrival_day=("on_arrival", "sum"),
                         n_same_day=("same_day", "sum"))
                    .reset_index()
                    .sort_values(["n_on_arrival_day", "n_night_changes", "personnel_no"],
                                 ascending=[False, False, True]))

days = pd.date_range("2025-12-29", "2026-06-28").strftime("%Y-%m-%d")
share_days = sum(d in arrival_days for d in days) / len(days)

top = per_person["personnel_no"].iloc[0]
others = nights[nights["personnel_no"] != top]
share_others = others["on_arrival"].mean()
print(per_person.head())
print(round(share_days, 3), round(share_others, 3))
```

## Check

```python
c.frame("per_person", order=True, rows_msg="One row per person with at least one change to a night shift.")
c.value("share_days", tol=1e-3, msg="Count the days from 29 December 2025 up to and including 28 June 2026.")
c.value("share_others", tol=1e-3, msg="Leave out only the person at the top of the table.")
```

## Wrong: arrival at any terminal

```python
import pandas as pd
changes = pd.read_csv("data/roster_changes.csv", dtype=str)
calls = pd.read_csv("data/vessel_calls.csv", dtype=str)
arrival_days = set(calls[calls["service"] == "WCSA"]["ata"].str[:10]) | set(calls[calls["terminal"] == "VCT"]["ata"].str[:10])
nights = changes[changes["new_shift"] == "N"].copy()
nights["on_arrival"] = nights["date"].isin(arrival_days)
nights["same_day"] = nights["requested_at"].str[:10] == nights["date"]
per_person = nights.groupby("personnel_no").agg(n_night_changes=("date", "size"), n_on_arrival_day=("on_arrival", "sum"), n_same_day=("same_day", "sum")).reset_index().sort_values(["n_on_arrival_day", "n_night_changes", "personnel_no"], ascending=[False, False, True])
days = pd.date_range("2025-12-29", "2026-06-28").strftime("%Y-%m-%d")
share_days = sum(d in arrival_days for d in days) / len(days)
share_others = nights[nights["personnel_no"] != per_person["personnel_no"].iloc[0]]["on_arrival"].mean()
```

## Wrong: requested day compared with the timestamp

```python
import pandas as pd
changes = pd.read_csv("data/roster_changes.csv", dtype=str)
calls = pd.read_csv("data/vessel_calls.csv", dtype=str)
arrival_days = set(calls[(calls["service"] == "WCSA") & (calls["terminal"] == "VCT")]["ata"].str[:10])
nights = changes[changes["new_shift"] == "N"].copy()
nights["on_arrival"] = nights["date"].isin(arrival_days)
nights["same_day"] = nights["requested_at"] == nights["date"]
per_person = nights.groupby("personnel_no").agg(n_night_changes=("date", "size"), n_on_arrival_day=("on_arrival", "sum"), n_same_day=("same_day", "sum")).reset_index().sort_values(["n_on_arrival_day", "n_night_changes", "personnel_no"], ascending=[False, False, True])
days = pd.date_range("2025-12-29", "2026-06-28").strftime("%Y-%m-%d")
share_days = sum(d in arrival_days for d in days) / len(days)
share_others = nights[nights["personnel_no"] != per_person["personnel_no"].iloc[0]]["on_arrival"].mean()
```

## Hints

1. `ata` is a timestamp; its first ten characters are the date. A Python `set` of those dates makes `isin` easy.
2. `requested_at` is a timestamp too. Compare its date with `date`.
3. `pd.date_range(start, end)` includes both ends. The mean of a True/False column is the share of True values.

## Explanation

The top of the table looks striking: one driver switched to nights six times, every time on an arrival day, every time asked for that same afternoon. The base rates are what make it meaningful. About one day in seven was an arrival day, and the night changes of everybody else fall on arrival days at about that rate. Six out of six, against a base rate of one in seven, is very unlikely to be chance.

The second person in the table shows why counts alone mislead. They changed to nights more than twice as often, mostly on the day itself, but hardly ever on arrival days. Frequent changes are a pattern, but not *this* pattern.

What the roster cannot tell you is *why*. That is the subject of the brief at the end of this week.
