---
id: 92
title: "Last review: one number, eight traps"
type: predict
lang: python
week: 18
phase: 6
data: []
skills: [review, merge cardinality, missing values, string slicing, inclusive intervals]
minutes: 20
prompt: What is the value of result?
expr: result
answer: 25
---
## Task

The last exercise of the course goes back over the silent mistakes of the past months: eight of them in fifteen lines. Predict `result` before you run the code. Work it out on paper, step by step: how many rows has `m`, how many owners have a mean, what is the sum, and how many rows fall in the night?

## Code

```python
import numpy as np
import pandas as pd

calls = pd.DataFrame({
    "number": ["0612345678", "+31612345678", "0031612345678", "0612345679", None],
    "start": ["2026-03-29 01:30", "2026-03-29 02:30", "2026-03-29 03:30", "2026-04-02 12:00", "2026-04-03 01:00"],
    "duration_s": [60, 120, np.nan, 30, 45],
})
owners = pd.DataFrame({"number": ["+31612345678", "+31612345678", "+31612345679"], "owner": ["A", "B", "C"]})

calls["number"] = "+31" + calls["number"].str[-9:]
m = calls.merge(owners, on="number", how="left")
per_owner = m.groupby("owner")["duration_s"].mean()
night = pd.to_datetime(m["start"]).dt.hour.between(1, 3).sum()

result = len(m) + per_owner.count() + int(m["duration_s"].sum() // 60) + night
```

## Explanation

Step by step:

1. **Normalisation.** The last nine digits make the first three numbers identical (`+31612345678`). `None` stays empty: `"+31" + NaN` is `NaN`.
2. **Merge.** The number has two owners (a reissued number, or two subscriptions). Each of the three calls matches both: 6 rows. The fourth call matches C: 1 row. The empty number matches nothing, and a left join keeps it: 1 row. `len(m)` is **8**.
3. **Group means.** `groupby` drops the empty owner. A and B each have the durations 60, 120 and NaN; the mean skips NaN, so both are 90. C is 30. Three owners with a mean: **3**.
4. **Sum.** NaN is skipped: 60 + 120 twice, plus 30, plus 45 for the row without an owner = 435 seconds. `435 // 60` = **7**.
5. **Night.** `between(1, 3)` includes hour 3, so 03:30 counts. Six rows from the first three calls and the call at 01:00: **7**. (And 02:30 on 29 March did not exist in Dutch time; pandas does not know that without a time zone.)

8 + 3 + 7 + 7 = **25**. Every step is plausible code, and every step hides a decision: duplicates from the merge, NaN skipped silently, an inclusive bound, a time that never happened. That is the craft you have practised: not knowing all functions, but knowing where to look.
