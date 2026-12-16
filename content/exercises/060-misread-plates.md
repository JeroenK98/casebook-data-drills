---
id: 60
title: Misread plates
type: build
lang: python
week: 12
phase: 4
data: [anpr_reads.csv, vehicle_register.csv]
skills: [candidate generation, confusion pairs, unique matches]
minutes: 30
---
## Task

ANPR cameras confuse characters that look alike, especially at night: `0` and `O`, `8` and `B`, `1` and `I`, `5` and `S`, `2` and `Z`, `Q` read as `O`, `D` read as `0`. A read that matches no registered plate is often one of these.

The starter gives `CONFUSION`: for each character as **read**, the characters it may really have been.

1. Define `n_unknown`: the number of reads whose plate (the register without dashes) is not in the register.
2. For each **distinct** unknown plate, make every variant with **one** character replaced according to `CONFUSION`, and keep the variants that are registered plates. If exactly one remains, the read is *resolved* to it.
3. Define `fixes`: one row per resolved distinct plate, with the columns `plate_read` and `plate` (the registered plate, without dashes), sorted by `plate_read`. Define `n_resolved_reads`: the number of **reads** that are resolved, and `n_ambiguous`: the number of distinct unknown plates with more than one candidate.

## Starter

```python
import pandas as pd

reads = pd.read_csv("data/anpr_reads.csv")
reg = pd.read_csv("data/vehicle_register.csv", dtype=str)

CONFUSION = {
    "O": ["0", "Q"], "0": ["O", "D"], "B": ["8"], "8": ["B"], "I": ["1"], "1": ["I"],
    "S": ["5"], "5": ["S"], "Z": ["2"], "2": ["Z"],
}

n_unknown = ...
fixes = ...
n_resolved_reads = ...
n_ambiguous = ...
```

## Solution

```python
import pandas as pd

reads = pd.read_csv("data/anpr_reads.csv")
reg = pd.read_csv("data/vehicle_register.csv", dtype=str)

CONFUSION = {
    "O": ["0", "Q"], "0": ["O", "D"], "B": ["8"], "8": ["B"], "I": ["1"], "1": ["I"],
    "S": ["5"], "5": ["S"], "Z": ["2"], "2": ["Z"],
}

known = set(reg["plate"].str.replace("-", "", regex=False))
unknown = reads[~reads["plate_read"].isin(known)]
n_unknown = len(unknown)


def candidates(plate):
    found = set()
    for i, ch in enumerate(plate):
        for alt in CONFUSION.get(ch, []):
            variant = plate[:i] + alt + plate[i + 1:]
            if variant in known:
                found.add(variant)
    return found


cands = {p: candidates(p) for p in unknown["plate_read"].unique()}
fixes = pd.DataFrame([(p, next(iter(c))) for p, c in cands.items() if len(c) == 1],
                     columns=["plate_read", "plate"]).sort_values("plate_read").reset_index(drop=True)
n_ambiguous = sum(len(c) > 1 for c in cands.values())
n_resolved_reads = int(unknown["plate_read"].isin(set(fixes["plate_read"])).sum())
print(n_unknown, len(fixes), n_resolved_reads, n_ambiguous)
```

## Check

```python
c.value("n_unknown")
c.frame("fixes", rows_msg="One row per distinct unknown plate with exactly one registered candidate.")
c.value("n_resolved_reads", msg="Count reads, not distinct plates.")
c.value("n_ambiguous")
```

## Wrong: confusion in one direction only

```python
import pandas as pd
reads = pd.read_csv("data/anpr_reads.csv")
reg = pd.read_csv("data/vehicle_register.csv", dtype=str)
C = {"0": ["O"], "8": ["B"], "1": ["I"], "5": ["S"], "2": ["Z"]}
known = set(reg["plate"].str.replace("-", "", regex=False))
u = reads[~reads["plate_read"].isin(known)]
n_unknown = len(u)
def cand(p):
    return {p[:i] + a + p[i + 1:] for i, ch in enumerate(p) for a in C.get(ch, []) if p[:i] + a + p[i + 1:] in known}
cs = {p: cand(p) for p in u["plate_read"].unique()}
fixes = pd.DataFrame([(p, next(iter(c))) for p, c in cs.items() if len(c) == 1], columns=["plate_read", "plate"]).sort_values("plate_read").reset_index(drop=True)
n_ambiguous = sum(len(c) > 1 for c in cs.values())
n_resolved_reads = int(u["plate_read"].isin(set(fixes["plate_read"])).sum())
```

## Wrong: distinct plates counted instead of reads

```python
import pandas as pd
reads = pd.read_csv("data/anpr_reads.csv")
reg = pd.read_csv("data/vehicle_register.csv", dtype=str)
C = {"O": ["0", "Q"], "0": ["O", "D"], "B": ["8"], "8": ["B"], "I": ["1"], "1": ["I"], "S": ["5"], "5": ["S"], "Z": ["2"], "2": ["Z"]}
known = set(reg["plate"].str.replace("-", "", regex=False))
u = reads[~reads["plate_read"].isin(known)]
n_unknown = len(u)
def cand(p):
    return {p[:i] + a + p[i + 1:] for i, ch in enumerate(p) for a in C.get(ch, []) if p[:i] + a + p[i + 1:] in known}
cs = {p: cand(p) for p in u["plate_read"].unique()}
fixes = pd.DataFrame([(p, next(iter(c))) for p, c in cs.items() if len(c) == 1], columns=["plate_read", "plate"]).sort_values("plate_read").reset_index(drop=True)
n_ambiguous = sum(len(c) > 1 for c in cs.values())
n_resolved_reads = len(fixes)
```

## Hints

1. Make a `set` of registered plates without dashes; membership tests on a set are fast.
2. Loop over the positions of the plate; for each character, loop over its alternatives in `CONFUSION`, and build the variant with slicing: `p[:i] + alt + p[i + 1:]`.
3. Work on distinct plates (`unique()`), then count reads with `isin`.

## Explanation

Every misread that you can resolve is a sighting you would otherwise miss, and misreads are most common at night, when the interesting traffic happens. A search for a plate should therefore always include its likely misreads.

In this data every unknown plate has exactly one candidate, but with a larger register that will not hold. Resolving only when there is exactly one candidate is the cautious rule. With two candidates, picking the first is a guess presented as a fact; it can put a vehicle at a place where it never was. Ambiguous reads can still be useful, as long as you report them as "this plate or that one" and look for other evidence, such as the time and direction fitting a known trip.
