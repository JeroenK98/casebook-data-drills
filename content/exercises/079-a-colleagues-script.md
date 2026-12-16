---
id: 79
title: A colleague's script
type: fix
lang: python
week: 16
phase: 6
data: [cell_dump_vct.csv, subscriptions.csv]
skills: [code review, interval conditions, validity dates, deduplication order]
minutes: 35
---
## Task

A colleague asks you to review their script before the results go into a report. The question: **which phones were active at the terminal fence between 01:00 and 03:00** (03:00 itself not included) during each of the two cell dump nights, and who held the subscription at that moment?

The intended result is `fence`: one row per night (`dump_request`) and number, with `n_events` (events between 01:00 and 03:00), `contract` and `owner_person_id` of the subscription **valid on the day of the events** (from `start_date` up to and including `end_date`, which is empty for subscriptions still running); sorted by `dump_request`, then `msisdn`. And `per_night`: the number of different phones per night, columns `dump_request` and `n_phones`.

The script runs without errors. It contains **three** mistakes. Find and fix them.

## Starter

```python
import pandas as pd

dump = pd.read_csv("data/cell_dump_vct.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)

dump["hour"] = dump["timestamp"].str[11:13].astype(int)
window = dump[dump["hour"].between(1, 3)]

counts = window.groupby(["dump_request", "msisdn"]).size().reset_index(name="n_events")
counts["day"] = window.drop_duplicates("msisdn").set_index("msisdn")["timestamp"].str[:10].reindex(counts["msisdn"]).to_numpy()

fence = counts.merge(subs[["msisdn", "contract", "owner_person_id"]], on="msisdn", how="left")
fence = fence.drop(columns="day").sort_values(["dump_request", "msisdn"]).reset_index(drop=True)

per_night = window.drop_duplicates("msisdn").groupby("dump_request").size().reset_index(name="n_phones")
print(fence.head(10))
print(per_night)
```

## Solution

```python
import pandas as pd

dump = pd.read_csv("data/cell_dump_vct.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)

dump["hour"] = dump["timestamp"].str[11:13].astype(int)
window = dump[(dump["hour"] >= 1) & (dump["hour"] < 3)]                 # 1: 03:00 not included

counts = (window.assign(day=window["timestamp"].str[:10])
                .groupby(["dump_request", "msisdn", "day"]).size().reset_index(name="n_events"))

valid = counts.merge(subs[["msisdn", "start_date", "end_date", "contract", "owner_person_id"]], on="msisdn", how="left")
ok = (valid["start_date"] <= valid["day"]) & (valid["end_date"].isna() | (valid["end_date"] >= valid["day"]))
fence = (valid[ok | valid["start_date"].isna()]                           # 2: only the subscription valid that day
           [["dump_request", "msisdn", "n_events", "contract", "owner_person_id"]]
           .sort_values(["dump_request", "msisdn"]).reset_index(drop=True))

per_night = (window.drop_duplicates(["dump_request", "msisdn"])               # 3: per night, not overall
                   .groupby("dump_request").size().reset_index(name="n_phones"))
print(fence.head(10))
print(per_night)
```

## Check

```python
c.frame("fence", order=True, rows_msg="One row per night and number: the window, and the subscription valid on that day.")
c.frame("per_night", order=True)
```

## Wrong: only the window fixed

```python
import pandas as pd
dump = pd.read_csv("data/cell_dump_vct.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)
dump["hour"] = dump["timestamp"].str[11:13].astype(int)
window = dump[(dump["hour"] >= 1) & (dump["hour"] < 3)]
counts = window.groupby(["dump_request", "msisdn"]).size().reset_index(name="n_events")
fence = counts.merge(subs[["msisdn", "contract", "owner_person_id"]], on="msisdn", how="left").sort_values(["dump_request", "msisdn"]).reset_index(drop=True)
per_night = window.drop_duplicates(["dump_request", "msisdn"]).groupby("dump_request").size().reset_index(name="n_phones")
```

## Wrong: window and dates fixed, count still overall

```python
import pandas as pd
dump = pd.read_csv("data/cell_dump_vct.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)
dump["hour"] = dump["timestamp"].str[11:13].astype(int)
window = dump[(dump["hour"] >= 1) & (dump["hour"] < 3)]
counts = window.assign(day=window["timestamp"].str[:10]).groupby(["dump_request", "msisdn", "day"]).size().reset_index(name="n_events")
v = counts.merge(subs[["msisdn", "start_date", "end_date", "contract", "owner_person_id"]], on="msisdn", how="left")
ok = (v["start_date"] <= v["day"]) & (v["end_date"].isna() | (v["end_date"] >= v["day"]))
fence = v[ok | v["start_date"].isna()][["dump_request", "msisdn", "n_events", "contract", "owner_person_id"]].sort_values(["dump_request", "msisdn"]).reset_index(drop=True)
per_night = window.drop_duplicates("msisdn").groupby("dump_request").size().reset_index(name="n_phones")
```

## Hints

1. `between(1, 3)` includes both ends. What happens to an event at 03:40?
2. How many rows does `subscriptions.csv` have for some numbers? Look at "Same number, new owner".
3. `drop_duplicates("msisdn")` keeps the first row of each number, whichever night it was.

## Explanation

The three mistakes are of three kinds you will meet in every review. An **interval** that includes an end it should not (`between` is inclusive; hours 1 to 3 include 03:59). A **join** on a key that is not unique, because numbers are reissued: the old owner and the new one both appear, and the event count is doubled. A **deduplication** done at the wrong level, so that a phone that was there both nights counts only for the first.

None of them raises an error, and the result looks plausible. That is why review means checking intermediate results against what you expect: how many rows, how many per key, which dates.

When you review a colleague's code, report it the way you would want to hear it: what the code does, where the result changes, and by how much.
