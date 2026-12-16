---
id: 33
title: More calls than there were
type: fix
lang: python
week: 7
phase: 3
data: [cdr_provider_a.csv, subscriptions.csv]
skills: [many-to-one checks, row counts around merges]
minutes: 15
---
## New

`.fillna(value)` replaces missing values: `df["owner"].fillna("unknown")`. Handy, and dangerous: it can also hide that something was missing for a reason. This *Fix* exercise is about a merge that produces more rows than went in.

## Task

A colleague counted, per provider of the other party, how many voice and sms events provider A's targets had. The total came out higher than the number of voice and sms events in the file, which cannot be. Fix the script so that `per_provider` (columns `provider` and `n`) is right, and the counts add up to the events.

Unregistered or unknown numbers should end up under the provider `unknown`.

## Starter

```python
import pandas as pd

cdr = pd.read_csv("data/cdr_provider_a.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)

ev = cdr[cdr["event_type"] != "data"].copy()
ev["other"] = ev["b_number"].where(ev["a_number"] == ev["target"], ev["a_number"])

linked = ev.merge(subs[["msisdn", "provider"]], left_on="other", right_on="msisdn", how="left")
linked["provider"] = linked["provider"].fillna("unknown")
per_provider = linked.groupby("provider").size().reset_index(name="n")
print(len(ev), per_provider["n"].sum())
```

## Solution

```python
import pandas as pd

cdr = pd.read_csv("data/cdr_provider_a.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)

ev = cdr[cdr["event_type"] != "data"].copy()
ev["other"] = ev["b_number"].where(ev["a_number"] == ev["target"], ev["a_number"])

current = subs[subs["end_date"].isna()]
linked = ev.merge(current[["msisdn", "provider"]], left_on="other", right_on="msisdn",
                  how="left", validate="many_to_one")
linked["provider"] = linked["provider"].fillna("unknown")
per_provider = linked.groupby("provider").size().reset_index(name="n")
print(len(ev), per_provider["n"].sum())
```

## Check

```python
c.frame("per_provider")
```

## Wrong: inner join

```python
import pandas as pd
cdr = pd.read_csv("data/cdr_provider_a.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)
ev = cdr[cdr["event_type"] != "data"].copy()
ev["other"] = ev["b_number"].where(ev["a_number"] == ev["target"], ev["a_number"])
cur = subs[subs["end_date"].isna()]
linked = ev.merge(cur[["msisdn", "provider"]], left_on="other", right_on="msisdn")
per_provider = linked.groupby("provider").size().reset_index(name="n")
```

## Hints

1. Compare `len(ev)` with `len(linked)`. A left join can only make rows **more** if a key on the right is not unique.
2. Which numbers appear more than once in `subscriptions`? `subs[subs["msisdn"].duplicated(keep=False)]`.
3. Keep only the subscriptions that are still running, and add `validate="many_to_one"` to prove the key is now unique.

## Explanation

Numbers move between providers (porting) and are reissued to new owners, so `subscriptions` has more than one row for some numbers. Joining on such a key duplicates every event with that number. The total goes up by a few percent, which is easy to miss and impossible to explain later.

The habit that catches this costs one line: compare row counts before and after every merge. A left join that adds rows means the key on the right is not unique.

Picking the *current* subscription answers "which provider is this number with now?". For "which provider was it with at the time of the call?" you need the dates, which is "The subscriber at the time".
