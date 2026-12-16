---
id: 28
title: "Check digits II: handsets"
type: build
lang: python
week: 6
phase: 2
data: [handset_history.csv]
skills: [Luhn algorithm, string slicing]
minutes: 25
---
## Task

A handset's IMEI has 15 digits: an 8-digit *type allocation code* (TAC, which identifies the make and model), a 6-digit serial number and a check digit. The check digit uses the **Luhn algorithm**:

1. Take the first 14 digits. Starting from the **right**, double every second digit, beginning with the rightmost one. If doubling gives a number above 9, subtract 9.
2. Add up all 14 digits (the doubled ones and the others).
3. The check digit is the number you must add to reach a multiple of 10: `(10 - total % 10) % 10`.

Write `luhn_ok(imei)`, returning `True` for a valid 15-digit IMEI and `False` for anything else (wrong length, letters, wrong check digit). Spaces and dashes in the input are allowed and should be ignored.

A seizure report lists the handsets below. Define:

- `report_ok`: a list of `True`/`False`, one per handset in the report;
- `n_tacs`: the number of different TACs in `handset_history.csv`;
- `tac_counts`: a DataFrame with columns `tac` and `n_imsi`: how many different SIM cards (`imsi`) were ever seen in a handset of that TAC, sorted by `n_imsi` from high to low, then by `tac`.

## Starter

```python
import pandas as pd

hist = pd.read_csv("data/handset_history.csv", dtype=str)

report = ["990204552442741", "99001234831499 5", "99-012507-634670", "990118704955890", "9901190236276"]


def luhn_ok(imei):
    ...


report_ok = ...
n_tacs = ...
tac_counts = ...
```

## Solution

```python
import pandas as pd

hist = pd.read_csv("data/handset_history.csv", dtype=str)

report = ["990204552442741", "99001234831499 5", "99-012507-634670", "990118704955890", "9901190236276"]


def luhn_ok(imei):
    digits = imei.replace(" ", "").replace("-", "")
    if len(digits) != 15 or not digits.isdigit():
        return False
    total = 0
    for i, d in enumerate(reversed(digits[:14])):
        n = int(d)
        if i % 2 == 0:          # the rightmost of the 14, then every second one
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return (10 - total % 10) % 10 == int(digits[14])


report_ok = [luhn_ok(x) for x in report]

hist["tac"] = hist["imei"].str[:8]
n_tacs = hist["tac"].nunique()
tac_counts = (hist.groupby("tac")["imsi"].nunique()
                  .reset_index(name="n_imsi")
                  .sort_values(["n_imsi", "tac"], ascending=[False, True]))
print(report_ok, n_tacs)
print(tac_counts.head())
```

## Check

```python
c.has("luhn_ok", "callable")
for raw, want in [("490154203237518", True), ("490154203237517", False), ("49015420323751", False), ("4901542032375X8", False), ("49-015420-323751-8", True)]:
    try:
        got = U["luhn_ok"](raw)
    except Exception as e:
        got = f"error: {type(e).__name__}"
    c.ok(got == want, f"luhn_ok({raw!r}) is {want}.", f"luhn_ok({raw!r}) gives {got!r}; expected {want}.", "value")
c.collection("report_ok", ordered=True)
c.value("n_tacs", msg="The TAC is the first eight digits.")
c.frame("tac_counts", order=True)
```

## Wrong: doubling the other digits

```python
import pandas as pd
hist = pd.read_csv("data/handset_history.csv", dtype=str)
report = ["990204552442741", "99001234831499 5", "99-012507-634670", "990118704955890", "9901190236276"]
def luhn_ok(imei):
    d = imei.replace(" ", "").replace("-", "")
    if len(d) != 15 or not d.isdigit():
        return False
    total = 0
    for i, x in enumerate(reversed(d[:14])):
        n = int(x)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return (10 - total % 10) % 10 == int(d[14])
report_ok = [luhn_ok(x) for x in report]
hist["tac"] = hist["imei"].str[:8]
n_tacs = hist["tac"].nunique()
tac_counts = hist.groupby("tac")["imsi"].nunique().reset_index(name="n_imsi").sort_values(["n_imsi", "tac"], ascending=[False, True])
```

## Wrong: rows instead of SIM cards

```python
import pandas as pd
hist = pd.read_csv("data/handset_history.csv", dtype=str)
report = ["990204552442741", "99001234831499 5", "99-012507-634670", "990118704955890", "9901190236276"]
def luhn_ok(imei):
    d = imei.replace(" ", "").replace("-", "")
    if len(d) != 15 or not d.isdigit():
        return False
    s = 0
    for i, x in enumerate(reversed(d[:14])):
        n = int(x) * (2 if i % 2 == 0 else 1)
        s += n - 9 if n > 9 else n
    return (10 - s % 10) % 10 == int(d[14])
report_ok = [luhn_ok(x) for x in report]
hist["tac"] = hist["imei"].str[:8]
n_tacs = hist["tac"].nunique()
tac_counts = hist.groupby("tac").size().reset_index(name="n_imsi").sort_values(["n_imsi", "tac"], ascending=[False, True])
```

## Hints

1. Clean first, then test the shape: `len(d) == 15 and d.isdigit()`.
2. `reversed(d[:14])` walks the first 14 digits from the right; with `enumerate`, position 0 is the rightmost digit and must be doubled.
3. A well-known valid test IMEI is `490154203237518`. Use it to test your function before you use it on the report.

## Explanation

The two check-digit schemes you have now written are typical: a weighted sum, a modulus, a rule for the leftover. Luhn catches every single wrong digit and most swaps of neighbouring digits. In a report typed by hand, that is most of the errors that happen.

Doubling the wrong set of digits is the classic Luhn bug, and the test IMEI catches it at once. That is the reason to test a function on a known case before you trust it on data.

The TAC part of an IMEI tells you the make and model. In the data the TACs are fictional (they start with `99`), but the analysis is the same: many SIM cards in handsets of one rare model can be a lead, while a popular model means very little.
