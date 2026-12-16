---
id: 43
title: Phones that changed SIM
type: build
lang: python
week: 8
phase: 3
data: [handset_history.csv, subscriptions.csv]
skills: [grouping on IMEI, merges, string aggregation]
minutes: 25
---
## New

A `lambda` is a small function without a name, written in place: `lambda x: x.nunique()` is the same as a `def` that returns `x.nunique()`. Often used in `groupby(...).agg(...)` or `.apply`:

```python
reg.groupby("keeper_id")["plate"].agg(lambda s: ", ".join(sorted(s)))
```

## Task

A handset can hold different SIM cards over time. Someone who switches to a new prepaid number often keeps the same phone: the IMEI then links the old number to the new one.

`handset_history.csv` lists which SIM card (`imsi`) was seen in which handset (`imei`), from `first_seen` to `last_seen` (empty: still in use). Look only at combinations that were in use in 2026 (`last_seen` empty or from 2026-01-01).

Define `shared`: one row per IMEI that was used with **two or more phone numbers** in 2026, with the columns:

- `imei`;
- `n_numbers`;
- `numbers`: the numbers in the order they were first seen in that handset, joined with ` > ` (for example `+31600000001 > +31600000002`);

sorted by `imei`.

## Starter

```python
import pandas as pd

hist = pd.read_csv("data/handset_history.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)

shared = ...
```

## Solution

```python
import pandas as pd

hist = pd.read_csv("data/handset_history.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)

recent = hist[hist["last_seen"].isna() | (hist["last_seen"] >= "2026-01-01")]
withnum = recent.merge(subs[["imsi", "msisdn"]].drop_duplicates(), on="imsi", how="left", validate="many_to_one")

withnum = withnum.sort_values(["imei", "first_seen"])
shared = (withnum.groupby("imei")
                 .agg(n_numbers=("msisdn", "nunique"),
                      numbers=("msisdn", lambda s: " > ".join(dict.fromkeys(s))))
                 .reset_index())
shared = shared[shared["n_numbers"] >= 2].sort_values("imei")
print(shared)
```

## Check

```python
c.frame("shared", cols=["imei", "n_numbers", "numbers"])
```

## Wrong: SIM cards counted instead of numbers

```python
import pandas as pd
hist = pd.read_csv("data/handset_history.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)
r = hist[hist["last_seen"].isna() | (hist["last_seen"] >= "2026-01-01")]
w = r.merge(subs[["imsi", "msisdn"]].drop_duplicates(), on="imsi", how="left").sort_values(["imei", "first_seen"])
shared = w.groupby("imei").agg(n_numbers=("imsi", "nunique"), numbers=("msisdn", lambda s: " > ".join(dict.fromkeys(s)))).reset_index()
shared = shared[shared["n_numbers"] >= 2].sort_values("imei")
```

## Wrong: alphabetical instead of in time

```python
import pandas as pd
hist = pd.read_csv("data/handset_history.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)
r = hist[hist["last_seen"].isna() | (hist["last_seen"] >= "2026-01-01")]
w = r.merge(subs[["imsi", "msisdn"]].drop_duplicates(), on="imsi", how="left")
shared = w.groupby("imei").agg(n_numbers=("msisdn", "nunique"), numbers=("msisdn", lambda s: " > ".join(sorted(set(s))))).reset_index()
shared = shared[shared["n_numbers"] >= 2].sort_values("imei")
```

## Hints

1. The number belongs to the SIM card: join on `imsi` with `subscriptions`.
2. Sort by `imei` and `first_seen` before grouping, so the numbers come in the order of use.
3. `" > ".join(dict.fromkeys(s))` joins the unique values of `s` in their original order.

## Explanation

Counting SIM cards instead of numbers gives false hits: when a number moves to another provider, it gets a new SIM card (a new IMSI) but stays the same number, usually in the same phone.

The IMEI is one of the most useful links in telecom data, because it survives a change of SIM card. A number that stops and a new number that starts in the same handset a day later is a strong indication that one user changed numbers. It is an indication, not proof: phones are sold, lent and shared.

Remember the three IMEIs you found. Two of them return in the casework, together with a third change where the phone was replaced as well, so that there the IMEI cannot help you.
