---
id: 35
title: How many rows after the merge?
type: predict
lang: python
week: 7
phase: 3
data: []
skills: [merge cardinality]
minutes: 10
prompt: How many rows does m have?
expr: len(m)
answer: 8
---
## Task

Predict `len(m)` before you run the code.

## Code

```python
import pandas as pd

calls = pd.DataFrame({
    "number": ["+31600000001", "+31600000001", "+31600000002", "+31600000003"],
    "duration_s": [60, 45, 300, 12],
})
subs = pd.DataFrame({
    "number": ["+31600000001", "+31600000001", "+31600000001", "+31600000002"],
    "provider": ["A", "B", "C", "A"],
})

m = calls.merge(subs, on="number", how="left")
```

## Explanation

Every row on the left is combined with **every** matching row on the right. The two calls of `...001` each match three subscriptions: 6 rows. The call of `...002` matches one: 1 row. The call of `...003` matches nothing, but a left join keeps it once, with an empty `provider`: 1 row. Total: **8**, from 4 calls.

Sum the durations of `m` and you get 2 × 3 × ... far more talk time than there was. A merge on a key that is not unique on either side is a *many-to-many* join. It is almost never what you want, and `validate="many_to_one"` would have raised an error here.
