---
title: Joins that do what you think
topic: joins
---
**Before a merge, ask: how many rows per key on each side?** If either side has duplicates, rows multiply.

```python
m = left.merge(right, on="key", how="left", validate="many_to_one")
```

`validate` raises an error if the right side has duplicate keys. Use it by default.

| Need | pandas | SQL |
| --- | --- | --- |
| keep all left rows | `how="left"` | `LEFT JOIN` |
| rows **without** a match (anti-join) | `merge(..., indicator=True)` then `_merge == "left_only"` | `WHERE NOT EXISTS (...)` |
| match within a time range | merge on the key, then filter on the times | `JOIN ... ON a.key = b.key AND a.t BETWEEN b.start AND b.end` |
| nearest record in time | `pd.merge_asof(..., by="key", direction="nearest", tolerance=...)`; both sides sorted | a window function or a correlated subquery |
| record valid on a date | filter `start <= day` and (`end` empty or `end >= day`) | the same in `ON` |

**Counts after a join.** A `LEFT JOIN` followed by a `WHERE` on the right table silently becomes an inner join: put the condition in `ON`.

**Names are not keys.** Match people and companies on identifiers (account, register number, date of birth). Use names only after cleaning, and report how many matches were ambiguous.

Documentation: [merge](https://pandas.pydata.org/docs/reference/api/pandas.merge.html), [merge_asof](https://pandas.pydata.org/docs/reference/api/pandas.merge_asof.html).
