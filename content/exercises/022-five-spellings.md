---
id: 22
title: One number, five spellings
type: build
lang: python
week: 5
phase: 2
data: [cdr_provider_b.csv]
skills: [string methods, functions, apply]
minutes: 25
---
## New

**Functions.** `def` gives a piece of code a name, inputs and an output (`return`). Indentation marks what belongs to it:

```python
def bare_plate(text):
    """Plate in capitals without dashes or spaces."""
    if text is None:
        return None
    return text.upper().replace("-", "").replace(" ", "")

bare_plate("80-fag-8")                       # '80FAG8'
reg["plate_key"] = reg["plate"].map(bare_plate)   # apply to every value
```

`.map(function)` runs the function on every value of a column. `pd.concat([df1, df2])` stacks tables with the same columns below each other. See [Python and pandas from zero](#/reference/00a-python-from-zero).

## Task

Provider B writes phone numbers the way its switch logged them. The same mobile number can appear as `0031605681757`, `0605681757` or `31605681757`. Before you can count or join anything, every number has to be written one way: the international E.164 form, `+31605681757`.

1. Write a function `normalise(number)` that takes one number as text and returns it in E.164 form. It must handle all three notations above, a number that is already in E.164 form, surrounding spaces, and missing values (return `None` for an empty string or `NaN`).
2. Use it on the columns `A_NR` and `B_NR` and define `n_numbers`: the number of **different** phone numbers that appear in either column (empty values do not count).

## Starter

```python
import pandas as pd

b = pd.read_csv("data/cdr_provider_b.csv", sep=";", dtype=str)
print(b["A_NR"].str[:3].value_counts())


def normalise(number):
    ...


n_numbers = ...
```

## Solution

```python
import pandas as pd

b = pd.read_csv("data/cdr_provider_b.csv", sep=";", dtype=str)


def normalise(number):
    """Return a Dutch phone number in E.164 form (+31...), or None if it is empty."""
    if not isinstance(number, str):
        return None
    n = number.strip().replace(" ", "")
    if n == "":
        return None
    if n.startswith("+"):
        return n
    if n.startswith("00"):
        return "+" + n[2:]
    if n.startswith("0"):
        return "+31" + n[1:]
    if n.startswith("31"):
        return "+" + n
    return n


a = b["A_NR"].map(normalise)
bb = b["B_NR"].map(normalise)
n_numbers = pd.concat([a, bb]).dropna().nunique()
print(n_numbers)
```

## Check

```python
c.has("normalise", "callable")
f = U["normalise"]
cases = {"0031605681757": "+31605681757", "0605681757": "+31605681757", "31605681757": "+31605681757",
         "+31605681757": "+31605681757", " 0605681757 ": "+31605681757"}
for raw, want in cases.items():
    try:
        got = f(raw)
    except Exception as e:
        got = f"error: {e}"
    c.ok(got == want, f"normalise({raw!r}) gives {want!r}.", f"normalise({raw!r}) gives {got!r}; expected {want!r}.", "value")
for empty in ("", float("nan"), None):
    try:
        got = f(empty)
    except Exception as e:
        got = f"error: {type(e).__name__}"
    c.ok(got is None, f"normalise({empty!r}) gives None.", f"normalise({empty!r}) gives {got!r}; expected None.", "value")
c.value("n_numbers", msg="Normalise both columns, combine them, drop empty values, then count distinct values.")
```

## Wrong: three notations forgotten

```python
import pandas as pd
b = pd.read_csv("data/cdr_provider_b.csv", sep=";", dtype=str)
def normalise(number):
    if not isinstance(number, str) or number.strip() == "":
        return None
    n = number.strip()
    if n.startswith("00"):
        return "+" + n[2:]
    if n.startswith("0"):
        return "+31" + n[1:]
    return n
n_numbers = pd.concat([b["A_NR"].map(normalise), b["B_NR"].map(normalise)]).dropna().nunique()
```

## Wrong: counting before normalising

```python
import pandas as pd
b = pd.read_csv("data/cdr_provider_b.csv", sep=";", dtype=str)
def normalise(number):
    if not isinstance(number, str) or number.strip() == "":
        return None
    n = number.strip()
    if n.startswith("+"):
        return n
    if n.startswith("00"):
        return "+" + n[2:]
    if n.startswith("0"):
        return "+31" + n[1:]
    return "+" + n
n_numbers = pd.concat([b["A_NR"], b["B_NR"]]).dropna().nunique()
```

## Hints

1. Order matters: test for `00` before you test for `0`.
2. `isinstance(number, str)` is False for `NaN` and `None`, which handles the missing values.
3. `pd.concat([col1, col2])` stacks two Series; then `.dropna().nunique()`.

## Explanation

Normalising keys is the unglamorous step that decides whether a join works. Here, without it, each person appears up to three times in a contact count. The function is short, but writing it as a function pays off: it can be tested on known cases (as the checks did), and reused on every other file.

A test list like the one in the checks is good practice in your own work too. When a new notation turns up in a later delivery, you add it to the list and see at once whether the function still does what it should.
