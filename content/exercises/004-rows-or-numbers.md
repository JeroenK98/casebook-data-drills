---
id: 4
title: Rows or numbers?
type: predict
lang: python
week: 1
phase: 1
data: []
skills: [count, nunique, missing values]
minutes: 10
prompt: What is the value of n?
expr: n
answer: 2
---
## Task

Read the code on the right **without running it** and predict the value of `n`. Write your prediction in the box, then run the code to compare.

This is the kind of line you will write many times: how many rows, how many different values. The difference between `count()` and `nunique()`, and how both treat empty values, decides whether a report says "five calls" or "three people".

## Code

```python
import pandas as pd

calls = pd.DataFrame({
    "a_number": ["+31600000001", "+31600000001", "+31600000002", "+31600000001", "+31600000003", "+31600000002"],
    "b_number": ["+31600000002", "+31600000003", "+31600000001", "+31600000002", None, "+31600000001"],
})

n = calls["b_number"].count() - calls["b_number"].nunique()
```

## Explanation

`count()` counts the values that are not empty: five of the six (the `None` is skipped). `nunique()` counts the different non-empty values: `...0002`, `...0003` and `...0001`, so three. Five minus three is **2**.

Both methods skip missing values by default. That is usually what you want, but not always: `nunique(dropna=False)` counts the empty value as a value of its own. When a result matters, check how many values were missing with `isna().sum()`.
