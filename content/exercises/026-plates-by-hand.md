---
id: 26
title: Plates typed by hand
type: build
lang: python
week: 5
phase: 2
data: [gate_transactions.csv, vehicle_register.csv]
skills: [str methods, regex replace, isin]
minutes: 20
---
## New

**Sets** hold unique values and answer "in both?" and "only in one?":

```python
a = {"80FAG8", "JD250I"}
b = {"JD250I", "XK11PP"}
a & b      # in both: {'JD250I'}
a - b      # only in a: {'80FAG8'}
```

In pandas, `.isin(values)` gives True for rows whose value is in a list or set: `reads[reads["plate_read"].isin(a)]`.

## Task

At the terminal gate, clerks type the truck's plate by hand. The register writes plates as `QK-482-T`; the gate file has `QK482T`, `qk-482-t`, `QK 482 T` and worse.

1. Write a function `plate_key(s)` that turns any of these spellings into one key: upper case, no spaces, no dashes (`QK482T`).
2. Define `n_unmatched`: the number of gate transactions whose plate, after normalising, is **not** found in the vehicle register (normalised the same way).
3. Define `trucks_per_haulier`: a DataFrame with columns `haulier` and `n_trucks` (different normalised plates per haulier), sorted by `n_trucks` from high to low, then `haulier`.

## Starter

```python
import pandas as pd

gate = pd.read_csv("data/gate_transactions.csv", dtype=str)
reg = pd.read_csv("data/vehicle_register.csv", dtype=str)
print(gate["truck_plate"].sample(15, random_state=1).tolist())


def plate_key(s):
    ...


n_unmatched = ...
trucks_per_haulier = ...
```

## Solution

```python
import pandas as pd

gate = pd.read_csv("data/gate_transactions.csv", dtype=str)
reg = pd.read_csv("data/vehicle_register.csv", dtype=str)


def plate_key(s):
    return s.upper().replace("-", "").replace(" ", "").strip()


gate["key"] = gate["truck_plate"].map(plate_key)
known = set(reg["plate"].map(plate_key))
n_unmatched = int((~gate["key"].isin(known)).sum())

trucks_per_haulier = (gate.groupby("haulier")["key"].nunique()
                          .reset_index(name="n_trucks")
                          .sort_values(["n_trucks", "haulier"], ascending=[False, True]))
print(n_unmatched)
print(trucks_per_haulier.head())
```

## Check

```python
c.has("plate_key", "callable")
for raw in ["QK482T", "qk-482-t", "QK 482 T", " QK-482-T "]:
    got = U["plate_key"](raw)
    c.ok(got == "QK482T", f"plate_key({raw!r}) gives 'QK482T'.", f"plate_key({raw!r}) gives {got!r}.", "value")
c.value("n_unmatched", msg="Normalise both sides the same way before comparing.")
c.frame("trucks_per_haulier", order=True)
```

## Wrong: only upper case

```python
import pandas as pd
gate = pd.read_csv("data/gate_transactions.csv", dtype=str)
reg = pd.read_csv("data/vehicle_register.csv", dtype=str)
def plate_key(s):
    return s.strip().upper()
gate["key"] = gate["truck_plate"].map(plate_key)
n_unmatched = int((~gate["key"].isin(set(reg["plate"].map(plate_key)))).sum())
trucks_per_haulier = gate.groupby("haulier")["key"].nunique().reset_index(name="n_trucks").sort_values(["n_trucks", "haulier"], ascending=[False, True])
```

## Wrong: raw plates counted

```python
import pandas as pd
gate = pd.read_csv("data/gate_transactions.csv", dtype=str)
reg = pd.read_csv("data/vehicle_register.csv", dtype=str)
def plate_key(s):
    return s.upper().replace("-", "").replace(" ", "")
gate["key"] = gate["truck_plate"].map(plate_key)
n_unmatched = int((~gate["key"].isin(set(reg["plate"].map(plate_key)))).sum())
trucks_per_haulier = gate.groupby("haulier")["truck_plate"].nunique().reset_index(name="n_trucks").sort_values(["n_trucks", "haulier"], ascending=[False, True])
```

## Hints

1. Print a sample of the raw values to see every variant you need to handle.
2. `str.upper()`, `str.replace("-", "")`, `str.replace(" ", "")`, `str.strip()`.
3. A set of known keys makes the lookup fast: `gate["key"].isin(known)`.

## Explanation

If you count different plates *before* normalising, one truck becomes four, and a haulier with thirty trucks seems to have a hundred. Every count of "different things" is only as good as the key it is counted on.

A normalising function should do one thing and be applied to **both** sides of a comparison. The ANPR cameras write plates without dashes too, so `plate_key` will be useful again in phase IV.
