---
id: 38
title: The subscriber at the time
type: build
lang: python
week: 8
phase: 3
data: [cdr_provider_a.csv, subscriptions.csv]
skills: [range joins in pandas, validity periods, open end dates]
minutes: 30
---
## Task

A subscription is valid from `start_date` up to and including `end_date`; an empty `end_date` means it is still running. Numbers are reissued and contracts are transferred, so "who owned this number?" only has an answer **for a given date**.

For all voice and sms events of provider A, find the owner of the other number **on the day of the event**.

Define:

- `attributed`: a DataFrame with the columns `other`, `owner_person_id` and `n` (events), one row per combination, sorted by `other` and then `owner_person_id`. Events whose other number had no registered owner on that day count under an empty `owner_person_id`.
- `changed`: a sorted list of the other numbers for which the owner at the time of at least one event differs from the current owner.

## Starter

```python
import pandas as pd

cdr = pd.read_csv("data/cdr_provider_a.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)

ev = cdr[cdr["event_type"] != "data"].copy()
ev["other"] = ev["b_number"].where(ev["a_number"] == ev["target"], ev["a_number"])
ev["day"] = ev["start_local"].str[:10]

attributed = ...
changed = ...
```

## Solution

```python
import pandas as pd

cdr = pd.read_csv("data/cdr_provider_a.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)

ev = cdr[cdr["event_type"] != "data"].copy()
ev["other"] = ev["b_number"].where(ev["a_number"] == ev["target"], ev["a_number"])
ev["day"] = ev["start_local"].str[:10]
ev["event_id"] = range(len(ev))

# 1. all candidate subscriptions per event (many-to-many on the number)
cand = ev.merge(subs[["msisdn", "start_date", "end_date", "owner_person_id"]],
                left_on="other", right_on="msisdn", how="left")
# 2. keep the one valid on the day; an empty end date means "still running"
end = cand["end_date"].fillna("9999-12-31")
valid = cand[(cand["start_date"] <= cand["day"]) & (cand["day"] <= end)]
# 3. one row per event again, keeping events without a valid subscription
at_time = ev.merge(valid[["event_id", "owner_person_id"]], on="event_id", how="left", validate="one_to_one")

attributed = (at_time.groupby(["other", "owner_person_id"], dropna=False).size()
                     .reset_index(name="n")
                     .sort_values(["other", "owner_person_id"]))

current = subs[subs["end_date"].isna()].set_index("msisdn")["owner_person_id"]
at_time["current_owner"] = at_time["other"].map(current)
diff = at_time["owner_person_id"].fillna("-") != at_time["current_owner"].fillna("-")
changed = sorted(at_time.loc[diff, "other"].unique())
print(changed)
print(attributed[attributed["other"].isin(changed)])
```

## Check

```python
c.frame("attributed", cols=["other", "owner_person_id", "n"],
        rows_msg="One row per other number and owner. Did events without an owner, or with an open end date, drop out?")
c.ok(int(U["attributed"]["n"].sum()) == int(S["attributed"]["n"].sum()),
     "Every event is counted exactly once.", f"The counts add up to {int(U['attributed']['n'].sum()):,} events; there are {int(S['attributed']['n'].sum()):,}.", "rows")
c.collection("changed")
```

## Wrong: open end dates dropped

```python
import pandas as pd
cdr = pd.read_csv("data/cdr_provider_a.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)
ev = cdr[cdr["event_type"] != "data"].copy()
ev["other"] = ev["b_number"].where(ev["a_number"] == ev["target"], ev["a_number"])
ev["day"] = ev["start_local"].str[:10]
cand = ev.merge(subs, left_on="other", right_on="msisdn", how="left")
valid = cand[(cand["start_date"] <= cand["day"]) & (cand["day"] <= cand["end_date"])]
attributed = valid.groupby(["other", "owner_person_id"], dropna=False).size().reset_index(name="n").sort_values(["other", "owner_person_id"])
current = subs[subs["end_date"].isna()].set_index("msisdn")["owner_person_id"]
changed = sorted(valid.loc[valid["owner_person_id"] != valid["other"].map(current), "other"].unique())
```

## Wrong: the current owner for every event

```python
import pandas as pd
cdr = pd.read_csv("data/cdr_provider_a.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)
ev = cdr[cdr["event_type"] != "data"].copy()
ev["other"] = ev["b_number"].where(ev["a_number"] == ev["target"], ev["a_number"])
current = subs[subs["end_date"].isna()][["msisdn", "owner_person_id"]]
m = ev.merge(current, left_on="other", right_on="msisdn", how="left")
attributed = m.groupby(["other", "owner_person_id"], dropna=False).size().reset_index(name="n").sort_values(["other", "owner_person_id"])
changed = []
```

## Hints

1. pandas has no "join where a date falls in a range". Merge on the number (this creates all candidate subscriptions per event), then filter on the dates.
2. Replace an empty `end_date` with a date far in the future before you compare: `fillna("9999-12-31")`. ISO dates compare correctly as text.
3. Give each event an id before the merge. After filtering, merge the result back onto the events with `how="left"`, so that events without a valid subscription stay in.

## Explanation

This pattern (*merge on the key, filter on the period, merge back*) is the pandas version of a range join, and you will use it for subscriptions, company directors, vehicle registrations and rentals alike. Three details decide whether it is right:

- **Open ends.** `NaN <= day` is `False`, so without `fillna` every subscription that is still running drops out: here that is nearly all of them.
- **Inclusive ends.** The subscription is valid *on* its end date. `<=` on both sides.
- **Nothing lost, nothing doubled.** The merge back with `validate="one_to_one"` proves that each event got at most one owner, and the left join keeps the events that got none.

One number changed hands in the middle of the period: a contract transferred to someone at the same address. With the current owner, every call before 16 March would be put to the wrong person.
