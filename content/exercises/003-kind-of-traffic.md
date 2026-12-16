---
id: 3
title: What kind of traffic?
type: build
lang: python
week: 1
phase: 1
data: [cdr_provider_a.csv]
skills: [value_counts, boolean filters, mean]
minutes: 15
---
## New

**Selecting rows.** A condition on a column gives True or False per row; put it inside `df[...]` to keep the True rows:

```python
port = cams[cams["road_to"] == "J_PORT"]     # == compares; = would assign
```

**Counting values.** `value_counts()` counts how often each value occurs, most frequent first. The mean of True/False is the share of Trues:

```python
cams["road_to"].value_counts()
(cams["road_to"] == "J_PORT").mean()          # share between 0 and 1
round(0.123456, 3)                            # 0.123
```

**Reading numbers as text.** `dtype={"target": str}` tells `read_csv` to keep that column as text. A phone number read as a number loses its `+` and any leading zero, and then no longer matches. The `{...}` is a *dictionary*: column name → type. See [Python and pandas from zero](#/reference/00a-python-from-zero).

## Task

Before analysing a number, you want to know how it is used: mostly calls, mostly text messages, or mostly mobile data?

For the target `+31603296553` in provider A's records, define:

- `counts`: a Series with the number of events per `event_type` for this target (as `value_counts()` gives it);
- `share_sms`: the fraction (between 0 and 1) of this target's events that are SMS.

Read the file with `dtype=str` for the phone number columns, so they stay text (see the hint for why).

## Starter

```python
import pandas as pd

df = pd.read_csv("data/cdr_provider_a.csv", dtype={"target": str, "a_number": str, "b_number": str})

counts = ...
share_sms = ...
```

## Solution

```python
import pandas as pd

df = pd.read_csv("data/cdr_provider_a.csv", dtype={"target": str, "a_number": str, "b_number": str})

mine = df[df["target"] == "+31603296553"]
counts = mine["event_type"].value_counts()
share_sms = (mine["event_type"] == "sms").mean()
print(counts)
print(round(share_sms, 3))
```

## Check

```python
c.frame("counts", rows_msg="One row per event type.")
c.value("share_sms", tol=1e-4, msg="Divide by this target's events only.")
```

## Wrong: all targets

```python
import pandas as pd
df = pd.read_csv("data/cdr_provider_a.csv", dtype=str)
counts = df["event_type"].value_counts()
share_sms = (df["event_type"] == "sms").mean()
```

## Wrong: share of the whole file

```python
import pandas as pd
df = pd.read_csv("data/cdr_provider_a.csv", dtype=str)
mine = df[df["target"] == "+31603296553"]
counts = mine["event_type"].value_counts()
share_sms = (mine["event_type"] == "sms").sum() / len(df)
```

## Hints

1. Without `dtype=str`, pandas reads `+31603296553` as the number 31603296553 and drops the plus; columns with empty cells even become floats like `3.16e+10`. Phone numbers are labels, not quantities.
2. First make a smaller frame with only this target's rows: `df[df["target"] == "..."]`.
3. The mean of a True/False column is the share of True values: `(mine["event_type"] == "sms").mean()`.

## Explanation

Two habits from this exercise come back every week. First, identifiers such as phone numbers, IMEIs, postcodes and bank accounts are text, even when they consist of digits: read them with `dtype=str`. Second, the mean of a boolean column is a share. It saves you from dividing by the wrong total, which is exactly what goes wrong when the denominator is the whole file instead of the filtered rows.
