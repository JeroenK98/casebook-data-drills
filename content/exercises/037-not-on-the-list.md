---
id: 37
title: Who is not on the list?
type: build
lang: python
week: 7
phase: 3
data: [roster_changes.csv, staff_register.csv]
skills: [anti-join, indicator=True]
minutes: 20
---
## New

`merge(..., how="outer", indicator=True)` adds a column `_merge` that says where each row came from: `both`, `left_only` or `right_only`. Filtering on it answers "who is on one list but not the other":

```python
m = a.merge(b, on="plate", how="outer", indicator=True)
m[m["_merge"] == "left_only"]
```

## Task

Roster changes are made by staff of VCT and warehouse W2. Using `roster_changes.csv` and `staff_register.csv`:

1. Define `never_changed`: a DataFrame with one row per **staff member of VCT or W2 who had no roster change at all**, with the columns `personnel_no`, `employer` and `role`, sorted by `personnel_no`.
2. Define `share_by_role`: for VCT and W2 together, per `role`, the number of staff (`n_staff`), the number who had at least one change (`n_changed`) and the share (`share_changed`), sorted by `share_changed` from high to low, then by `role`.

Use `merge(..., indicator=True)` for the first part.

## Starter

```python
import pandas as pd

changes = pd.read_csv("data/roster_changes.csv", dtype=str)
staff = pd.read_csv("data/staff_register.csv", dtype=str)

never_changed = ...
share_by_role = ...
```

## Solution

```python
import pandas as pd

changes = pd.read_csv("data/roster_changes.csv", dtype=str)
staff = pd.read_csv("data/staff_register.csv", dtype=str)

pool = staff[staff["employer"].isin(["VCT", "W2"])]
changed = changes[["personnel_no"]].drop_duplicates()

m = pool.merge(changed, on="personnel_no", how="left", indicator=True)
never_changed = (m[m["_merge"] == "left_only"][["personnel_no", "employer", "role"]]
                 .sort_values("personnel_no"))

m["changed"] = m["_merge"] == "both"
share_by_role = (m.groupby("role")
                  .agg(n_staff=("personnel_no", "size"), n_changed=("changed", "sum"))
                  .reset_index())
share_by_role["share_changed"] = share_by_role["n_changed"] / share_by_role["n_staff"]
share_by_role = share_by_role.sort_values(["share_changed", "role"], ascending=[False, True])
print(len(pool), len(never_changed))
print(share_by_role)
```

## Check

```python
c.frame("never_changed", cols=["personnel_no", "employer", "role"])
c.frame("share_by_role", tol=1e-4, rows_msg="One row per role at VCT and W2.")
```

## Wrong: duplicates not removed before the merge

```python
import pandas as pd
changes = pd.read_csv("data/roster_changes.csv", dtype=str)
staff = pd.read_csv("data/staff_register.csv", dtype=str)
pool = staff[staff["employer"].isin(["VCT", "W2"])]
m = pool.merge(changes[["personnel_no"]], on="personnel_no", how="left", indicator=True)
never_changed = m[m["_merge"] == "left_only"][["personnel_no", "employer", "role"]].sort_values("personnel_no")
m["changed"] = m["_merge"] == "both"
share_by_role = m.groupby("role").agg(n_staff=("personnel_no", "size"), n_changed=("changed", "sum")).reset_index()
share_by_role["share_changed"] = share_by_role["n_changed"] / share_by_role["n_staff"]
share_by_role = share_by_role.sort_values(["share_changed", "role"], ascending=[False, True])
```

## Wrong: all employers

```python
import pandas as pd
changes = pd.read_csv("data/roster_changes.csv", dtype=str)
staff = pd.read_csv("data/staff_register.csv", dtype=str)
m = staff.merge(changes[["personnel_no"]].drop_duplicates(), on="personnel_no", how="left", indicator=True)
never_changed = m[m["_merge"] == "left_only"][["personnel_no", "employer", "role"]].sort_values("personnel_no")
m["changed"] = m["_merge"] == "both"
share_by_role = m.groupby("role").agg(n_staff=("personnel_no", "size"), n_changed=("changed", "sum")).reset_index()
share_by_role["share_changed"] = share_by_role["n_changed"] / share_by_role["n_staff"]
share_by_role = share_by_role.sort_values(["share_changed", "role"], ascending=[False, True])
```

## Hints

1. Reduce the changes to one row per person first (`drop_duplicates`), or the merge multiplies staff who changed often.
2. `indicator=True` adds a column `_merge` with `left_only`, `right_only` or `both`.
3. `left_only` rows are your anti-join; `both` rows had at least one change.

## Explanation

An anti-join answers "who is missing?", and in pandas the clearest way to write it is a left merge with `indicator=True`. The `_merge` column also lets you count both groups in one go, as in the second part.

The share per role matters for what comes later. When you find that a particular person changed shifts often, the first question is: how often do people in that role change shifts at all? A number means little until you know its base rate.
