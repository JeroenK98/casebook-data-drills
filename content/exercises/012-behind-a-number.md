---
id: 12
title: Who is behind a number?
type: build
lang: python
week: 3
phase: 1
data: [subscriptions.csv]
skills: [isna, groupby, agg, missing values]
minutes: 20
---
## New

**Missing values.** An empty cell in a CSV file becomes `NaN` (not a number): pandas' "no value". `.isna()` gives True where a value is missing, `.notna()` the reverse:

```python
reg = pd.read_csv("data/vehicle_register.csv", dtype=str)
reg["keeper_id"].isna().sum()     # how many have no keeper
```

**Several summaries per group at once** with `.agg`, each as *new name = (column, function)*:

```python
reg.groupby("vehicle_type").agg(
    n=("plate", "size"),                # rows per group
    n_colours=("colour", "nunique"),    # different values
).reset_index()
```

Summing a True/False column counts the Trues, so `("unregistered", "sum")` counts the missing ones.

## Task

Prepaid SIM cards can be bought without registering a name. Per provider, how many subscriptions have **no registered owner**?

Define `result`, a DataFrame with one row per provider and the columns:

- `provider`;
- `n_subscriptions`: all subscriptions of that provider;
- `n_unregistered`: subscriptions where `owner_person_id` is empty;
- `share_unregistered`: the second divided by the first.

## Starter

```python
import pandas as pd

subs = pd.read_csv("data/subscriptions.csv", dtype=str)
print(subs.head())

result = ...
```

## Solution

```python
import pandas as pd

subs = pd.read_csv("data/subscriptions.csv", dtype=str)
subs["unregistered"] = subs["owner_person_id"].isna()

result = (subs.groupby("provider")
              .agg(n_subscriptions=("msisdn", "size"), n_unregistered=("unregistered", "sum"))
              .reset_index())
result["share_unregistered"] = result["n_unregistered"] / result["n_subscriptions"]
print(result)
```

## Check

```python
c.frame("result", cols=["provider", "n_subscriptions", "n_unregistered", "share_unregistered"], tol=1e-4)
```

## Wrong: count skips the empty values

```python
import pandas as pd
subs = pd.read_csv("data/subscriptions.csv", dtype=str)
result = subs.groupby("provider").agg(n_subscriptions=("owner_person_id", "count")).reset_index()
result["n_unregistered"] = subs[subs["owner_person_id"].isna()].groupby("provider").size().values
result["share_unregistered"] = result["n_unregistered"] / result["n_subscriptions"]
```

## Wrong: comparing with an empty string

```python
import pandas as pd
subs = pd.read_csv("data/subscriptions.csv", dtype=str)
subs["unregistered"] = subs["owner_person_id"] == ""
result = subs.groupby("provider").agg(n_subscriptions=("msisdn", "size"), n_unregistered=("unregistered", "sum")).reset_index()
result["share_unregistered"] = result["n_unregistered"] / result["n_subscriptions"]
```

## Hints

1. An empty cell in a CSV becomes `NaN` in pandas, not `""`. Test for it with `isna()`.
2. Make a True/False column first; summing it counts the True values.
3. `groupby("provider").agg(new_name=("column", "function"))` gives you several named results at once.

## Explanation

`count()` leaves out missing values. That is exactly what makes it dangerous as a denominator: counting `owner_person_id` per provider counts only the *registered* subscriptions, so the share of unregistered ones comes out too high.

Also notice that `== ""` finds nothing. pandas reads empty cells as `NaN` (unless you pass `keep_default_na=False`), and `NaN` is not equal to anything, not even to itself.
