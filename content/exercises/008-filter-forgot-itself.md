---
id: 8
title: The filter that forgot itself
type: fix
lang: python
week: 2
phase: 1
data: [manifests.csv]
skills: [chained filters]
minutes: 15
---
## Task

A colleague wrote this script to answer: *how many reefer containers (`45R1`) from Ecuador (`EC`) have a declared gross weight above 24,000 kg?*

It runs without errors and gives a plausible number. It is wrong. Find the mistake and fix it, so that `answer` holds the right count.

## Starter

```python
import pandas as pd

man = pd.read_csv("data/manifests.csv", dtype={"hs_code": str})

ec = man[man["origin_country"] == "EC"]
reefers = ec[ec["container_type"] == "45R1"]
heavy = man[man["declared_gross_kg"] > 24000]

answer = len(heavy)
print(answer)
```

## Solution

```python
import pandas as pd

man = pd.read_csv("data/manifests.csv", dtype={"hs_code": str})

ec = man[man["origin_country"] == "EC"]
reefers = ec[ec["container_type"] == "45R1"]
heavy = reefers[reefers["declared_gross_kg"] > 24000]

answer = len(heavy)
print(answer)
```

## Check

```python
c.value("answer", msg="Each step should start from the result of the step before.")
```

## Wrong: one condition lost

```python
import pandas as pd
man = pd.read_csv("data/manifests.csv")
heavy = man[(man["container_type"] == "45R1") & (man["declared_gross_kg"] > 24000)]
answer = len(heavy)
```

## Wrong: at least instead of above

```python
import pandas as pd
man = pd.read_csv("data/manifests.csv")
heavy = man[(man["origin_country"] == "EC") & (man["container_type"] == "45R1") & (man["declared_gross_kg"] >= 23990)]
answer = len(heavy)
```

## Hints

1. Print the length after each step. Does each number go down?
2. Look at which frame each filter is applied to.
3. Alternatively, write all three conditions in one filter: `man[(cond1) & (cond2) & (cond3)]`, each condition in brackets.

## Explanation

Step-by-step filtering is readable, but every step has to start from the previous one. Here the third filter starts from `man` again, so the first two filters are silently thrown away. The number it gives, all heavy containers, is plausible enough to pass unnoticed.

A habit that catches this: print `len()` after every step. Row counts in a chain of filters can only stay the same or go down.

Writing all conditions in one expression avoids the problem altogether. In pandas each condition needs brackets, because `&` binds more tightly than `==` and `>`.
