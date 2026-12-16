---
id: 31
title: The banana that vanished
type: fix
lang: python
week: 6
phase: 2
data: [manifests.csv]
skills: [dtype, zfill, codes as text]
minutes: 15
---
## Task

HS codes classify goods. Fresh bananas fall under heading `0803`, so their six-digit codes start with `0803`.

A colleague wanted the number of containers with bananas per country of origin. Their script ran, found nothing, and they nearly concluded that "no bananas were imported in the period". Fix it so that `per_origin` (columns `origin_country` and `n`, sorted by `n` from high to low, then by country) is right.

## Starter

```python
import pandas as pd

man = pd.read_csv("data/manifests.csv", dtype={"hs_code": str})

bananas = man[man["hs_code"].str.startswith("0803")]
per_origin = (bananas.groupby("origin_country").size()
                     .reset_index(name="n")
                     .sort_values(["n", "origin_country"], ascending=[False, True]))
print(per_origin)
```

## Solution

```python
import pandas as pd

man = pd.read_csv("data/manifests.csv", dtype={"hs_code": str})
print(man["hs_code"].str.len().value_counts())       # 5 digits? the leading zero is gone

man["hs_code"] = man["hs_code"].str.zfill(6)
bananas = man[man["hs_code"].str.startswith("0803")]
per_origin = (bananas.groupby("origin_country").size()
                     .reset_index(name="n")
                     .sort_values(["n", "origin_country"], ascending=[False, True]))
print(per_origin)
```

## Check

```python
c.frame("per_origin", order=True, rows_msg="Are all banana containers included?")
```

## Wrong: searching the description

```python
import pandas as pd
man = pd.read_csv("data/manifests.csv", dtype=str)
bananas = man[man["goods_description"] == "FRESH BANANAS"]
per_origin = bananas.groupby("origin_country").size().reset_index(name="n").sort_values(["n", "origin_country"], ascending=[False, True])
```

## Hints

1. `dtype=str` is right, but it cannot bring back what is not in the file. Look at the lengths of the codes.
2. Somewhere before this file was made, the codes were stored as numbers, and `080390` became `80390`.
3. `str.zfill(6)` pads with zeros on the left up to six characters.

## Explanation

Codes are not numbers, even when they consist of digits: HS codes, postcodes, phone numbers, account numbers, staff numbers. As soon as one passes through a program that treats it as a number (Excel is the usual suspect), leading zeros disappear, and every comparison with the official code fails without an error.

The tell-tale sign is in the lengths: HS codes have six digits, and a column with five-digit values has lost something. Check the length distribution of every code column you receive.

Matching on the description instead is no fix: `FRESH BANANAS` misses `FRESH BANANAS CAVENDISH` and `FRESH BANANAS ORGANIC`. Codes exist because descriptions vary.
