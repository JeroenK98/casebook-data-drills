---
id: 27
title: "Check digits I: containers"
type: build
lang: python
week: 6
phase: 2
data: [manifests.csv]
skills: [ISO 6346, functions, loops, dictionaries]
minutes: 35
---
## New

**Loops.** `for` repeats a block for every element; `zip` walks through two lists side by side; `enumerate` adds the position:

```python
total = 0
for pos, ch in enumerate("CSQU305438"):
    print(pos, ch)
```

A **list comprehension** builds a list in one line: `[c.upper() for c in "abc"]` gives `['A', 'B', 'C']`.

**Regular expressions** (`import re`) test the shape of text: `re.fullmatch(r"[A-Z]{4}\d{7}", text)` is true when the whole text is four capitals followed by seven digits. See the reference note on regular expressions.

## Task

A container number such as `QVLU8871603` has three parts: an owner code of three letters plus `U`, a six-digit serial number, and a **check digit** at the end. The check digit catches most typing errors, and that matters, because container numbers are often noted by hand, read off a photo or typed into a chat.

The ISO 6346 check digit is calculated like this:

1. Give each of the first ten characters a value. A digit keeps its own value. Letters count from `A` = 10 upwards, but **skip every multiple of 11**: `A` = 10, `B` = 12, `C` = 13, ..., `K` = 21, `L` = 23, ..., `U` = 32, `V` = 34, ..., `Z` = 38.
2. Multiply the value at position *i* (counting from 0) by 2 to the power *i*, and add up the results.
3. Take the sum modulo 11. If the result is 10, the check digit is 0.

Write:

- `check_digit(code10)`: returns the check digit (an `int`) for the first ten characters;
- `is_valid(number)`: returns `True` if a container number is valid. It must accept lower case and spaces (`qvlu 887160 3`), and return `False` for anything that is not four letters, six digits and a check digit.

Then, for the numbers a colleague noted from photos (in the starter), define:

- `valid_noted`: the valid ones, written in normal form (upper case, no spaces), in the order of the list;
- `candidates`: a dictionary with, for **each invalid noted number**, the sorted list of containers in the manifests that differ from it in exactly one position;
- `n_invalid_manifest`: the number of container numbers in the manifests that are not valid.

## Starter

```python
import pandas as pd

man = pd.read_csv("data/manifests.csv", dtype=str)

noted = ["KZRU2638979", "zptu 597835 1", "QBSU3930099", "QVLU8871803", "VQNU 139264 2", "QBSU2369893"]


def check_digit(code10):
    ...


def is_valid(number):
    ...


valid_noted = ...
candidates = ...
n_invalid_manifest = ...
```

## Solution

```python
import re
import string

import pandas as pd

man = pd.read_csv("data/manifests.csv", dtype=str)

noted = ["KZRU2638979", "zptu 597835 1", "QBSU3930099", "QVLU8871803", "VQNU 139264 2", "QBSU2369893"]

# letter values: count up from 10, skipping multiples of 11
LETTER = {}
v = 10
for letter in string.ascii_uppercase:
    if v % 11 == 0:
        v += 1
    LETTER[letter] = v
    v += 1


def check_digit(code10):
    total = 0
    for i, ch in enumerate(code10):
        value = LETTER[ch] if ch.isalpha() else int(ch)
        total += value * 2 ** i
    return total % 11 % 10


def clean(number):
    return number.upper().replace(" ", "")


def is_valid(number):
    n = clean(number)
    if not re.fullmatch(r"[A-Z]{4}\d{7}", n):
        return False
    return check_digit(n[:10]) == int(n[10])


valid_noted = [clean(n) for n in noted if is_valid(n)]

known = man["container"].unique()


def differs_once(a, b):
    return len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1


candidates = {}
for n in noted:
    if not is_valid(n):
        candidates[n] = sorted(k for k in known if differs_once(clean(n), k))

n_invalid_manifest = int((~man["container"].map(is_valid)).sum())
print(valid_noted)
print(candidates)
print(n_invalid_manifest)
```

## Check

```python
c.has("check_digit", "callable")
c.has("is_valid", "callable")
for code, want in [("CSQU305438", 3), ("MSKU907032", 3), ("QVLU887160", int(S["check_digit"]("QVLU887160")))]:
    try:
        got = U["check_digit"](code)
    except Exception as e:
        got = f"error: {type(e).__name__}"
    c.ok(got == want, f"check_digit({code!r}) is {want}.", f"check_digit({code!r}) gives {got!r}; expected {want}.", "value")
for raw, want in [("qvlu 887160 3", True), ("QVLU8871603", True), ("QVLU8871604", False), ("QVLU887160", False), ("Q1LU8871603", False)]:
    try:
        got = U["is_valid"](raw)
    except Exception as e:
        got = f"error: {type(e).__name__}"
    c.ok(got == want, f"is_valid({raw!r}) is {want}.", f"is_valid({raw!r}) gives {got!r}; expected {want}.", "value")
c.collection("valid_noted", ordered=True)
c.value("candidates", msg="Only the invalid noted numbers are keys; compare their normal form with each manifest container.")
c.value("n_invalid_manifest")
```

## Wrong: letters counted without skipping

```python
import re, string
import pandas as pd
man = pd.read_csv("data/manifests.csv", dtype=str)
noted = ["KZRU2638979", "zptu 597835 1", "QBSU3930099", "QVLU8871803", "VQNU 139264 2", "QBSU2369893"]
LETTER = {l: 10 + i for i, l in enumerate(string.ascii_uppercase)}
def check_digit(code10):
    return sum((LETTER[c] if c.isalpha() else int(c)) * 2 ** i for i, c in enumerate(code10)) % 11 % 10
def is_valid(number):
    n = number.upper().replace(" ", "")
    return bool(re.fullmatch(r"[A-Z]{4}\d{7}", n)) and check_digit(n[:10]) == int(n[10])
valid_noted = [n.upper().replace(" ", "") for n in noted if is_valid(n)]
candidates = {}
n_invalid_manifest = int((~man["container"].map(is_valid)).sum())
```

## Wrong: spaces not removed

```python
import re, string
import pandas as pd
man = pd.read_csv("data/manifests.csv", dtype=str)
noted = ["KZRU2638979", "zptu 597835 1", "QBSU3930099", "QVLU8871803", "VQNU 139264 2", "QBSU2369893"]
LETTER, v = {}, 10
for l in string.ascii_uppercase:
    if v % 11 == 0:
        v += 1
    LETTER[l] = v
    v += 1
def check_digit(code10):
    return sum((LETTER[c] if c.isalpha() else int(c)) * 2 ** i for i, c in enumerate(code10)) % 11 % 10
def is_valid(number):
    n = number.upper()
    return bool(re.fullmatch(r"[A-Z]{4}\d{7}", n)) and check_digit(n[:10]) == int(n[10])
valid_noted = [n.upper() for n in noted if is_valid(n)]
known = man["container"].unique()
candidates = {n: sorted(k for k in known if len(k) == len(n) and sum(a != b for a, b in zip(n.upper(), k)) == 1) for n in noted if not is_valid(n)}
n_invalid_manifest = int((~man["container"].map(is_valid)).sum())
```

## Hints

1. Build the letter table with a loop: a counter starting at 10, which jumps one further whenever it hits 11, 22 or 33.
2. `2 ** i` is 2 to the power `i`. `total % 11 % 10` handles the "10 becomes 0" rule in one go.
3. `re.fullmatch(r"[A-Z]{4}\d{7}", n)` checks the shape before you compute anything. For `candidates`, count the positions where two strings of equal length differ: `sum(a != b for a, b in zip(x, y))`.

## Explanation

Check digits turn "is this number right?" from a matter of trust into a calculation. Two of the six noted numbers fail, and for each the manifests offer a short list of what the photo probably said. That is a lead, not a fact: a one-character difference makes a candidate plausible, and the next step is to check it against something independent, such as the gate record or the terminal events.

Every container number in the manifests is valid. That says something about the source, too: the manifests come from systems that validate on input, while a note from a photo does not.

You will meet more check digits: IMEI numbers (next exercise), IBANs and IMO ship numbers all have one. When a source delivers an identifier with a check digit, test it before you link on it.
