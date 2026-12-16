---
id: 14
title: Where did the missing ones go?
type: predict
lang: python
week: 3
phase: 1
data: []
skills: [groupby, missing values]
minutes: 10
prompt: What is the value of total?
expr: total
answer: 4
---
## New

`df.loc[rows, column]` selects by *labels* and conditions, where `.iloc` selects by position:

```python
reg.loc[reg["colour"] == "black", "plate"]       # plates of black vehicles
reg.loc[reg["colour"] == "black", "colour"] = "zwart"   # change those values
```

This exercise is about what `groupby` does with rows whose group value is missing: predict before you run.

## Task

Predict the value of `total` before you run the code.

Five subscriptions, two of them without a registered owner. The code counts subscriptions per owner and adds up the counts.

## Code

```python
import pandas as pd

subs = pd.DataFrame({
    "msisdn": ["+31600000011", "+31600000012", "+31600000013", "+31600000014", "+31600000015"],
    "owner":  ["P001", None, "P002", "P001", None],
})
subs.loc[1, "owner"] = "P003"

per_owner = subs.groupby("owner").size()
total = per_owner.sum()
```

## Explanation

The line `subs.loc[1, "owner"] = "P003"` fills in one of the two missing owners, so one empty owner is left. `groupby` **drops rows whose key is missing** by default, so that subscription is in no group at all: P001 has 2, P002 has 1, P003 has 1, which adds up to **4**, not 5.

This is how numbers quietly go missing from a report: the groups add up to less than the total, and nothing warns you. Use `groupby("owner", dropna=False)` to keep a group for the missing key, and compare the sum of a grouped count with `len()` of the input when it matters.
