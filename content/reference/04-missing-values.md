---
title: Missing values and groupby
topic: pandas
---
Missing values (`NaN`, `None`, `NaT`) are skipped silently by most operations. Know which.

| Operation | What happens to missing values |
| --- | --- |
| `sum`, `mean`, `max` | skipped; `sum` of only `NaN` is `0` |
| `count` | counts non-missing values; `size` counts rows |
| `groupby("col")` | rows with a missing key are **dropped**; use `dropna=False` to keep them |
| `value_counts()` | missing values left out; `dropna=False` to show them |
| `==` comparisons | `NaN == NaN` is `False`; use `isna()` |
| string methods | return `NaN` for missing input; `"+31" + NaN` is `NaN` |
| `merge` | missing keys can match each other: drop them first |

**Fill on purpose.** `fillna(0)` is right for "paid out nothing" and wrong for "temperature unknown". Decide per column, and say so.

**Check.** `df.isna().sum()` before and after each step that could introduce gaps (joins, parsing, conversion).

Documentation: [working with missing data](https://pandas.pydata.org/docs/user_guide/missing_data.html).
