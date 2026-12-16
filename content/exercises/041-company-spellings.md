---
id: 41
title: Many ways to write a company
type: build
lang: python
week: 8
phase: 3
data: [manifests.csv, company_register.csv]
skills: [normalising names, regular expressions, matching rules]
minutes: 40
---
## New

`.apply(function)` runs a function on every value (on a Series) or every row (on a DataFrame with `axis=1`). `.assign(new=...)` adds columns and returns a new table, which reads well in a chain:

```python
reg.assign(plate_key=reg["plate"].apply(bare_plate))
```

For plain columns `.map` and `.apply` do the same; vectorised `.str` methods are faster when they suffice.

## Task

The consignee in a manifest is typed by a shipping agent somewhere in the world. The same company appears as `Ankerpunt Autobedrijf B.V.`, `ANKERPUNT AUTOBEDRIJF B.V`, `Ankerpunt Autobedrijf BV` and `Ankerpunt Autobedrijf B.V. (VELDHAVEN)`. Link the consignee spellings to the company register.

1. Write `name_key(name)`, which turns a name into a comparison key: upper case; text in brackets removed; `AND` written as `&`, with spaces around every `&`; full stops removed; any other character that is not a letter, digit, `&` or space replaced by a space; runs of spaces reduced to one; no spaces at the ends. So `Ankerpunt Autobedrijf B.V. (VELDHAVEN)` becomes `ANKERPUNT AUTOBEDRIJF BV`.
2. Match each **distinct consignee spelling** with these rules, in this order:
   - `exact`: its key equals the key of exactly one company in the register;
   - `ambiguous`: its key equals the key of more than one company; or the spelling has no legal form and fits more than one company once their legal form (`BV`, `VOF`, `NV` at the end of the key) is left off;
   - `without legal form`: the spelling has no legal form and fits exactly one company once their legal form is left off;
   - `none`: anything else.

Define `matches` (columns `consignee`, `register_number` (empty unless the status is `exact` or `without legal form`), `status`), sorted by `consignee`, and `status_counts` (columns `status`, `n_spellings`, `n_containers`), sorted by `status`.

## Starter

```python
import re

import pandas as pd

man = pd.read_csv("data/manifests.csv", dtype=str)
reg = pd.read_csv("data/company_register.csv", dtype=str)
print(sorted(man["consignee"].unique())[:30])


def name_key(name):
    ...


matches = ...
status_counts = ...
```

## Solution

```python
import re

import pandas as pd

man = pd.read_csv("data/manifests.csv", dtype=str)
reg = pd.read_csv("data/company_register.csv", dtype=str)

FORMS = {"BV", "VOF", "NV"}


def name_key(name):
    s = name.upper()
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"\bAND\b", "&", s)
    s = s.replace("&", " & ").replace(".", "")
    s = re.sub(r"[^A-Z0-9& ]", " ", s)
    return " ".join(s.split())


def without_form(key):
    words = key.split()
    while words and words[-1] in FORMS:
        words = words[:-1]
    return " ".join(words)


reg["key"] = reg["name"].map(name_key)
reg["base"] = reg["key"].map(without_form)
by_key = reg.groupby("key")["register_number"].apply(list)
by_base = reg.groupby("base")["register_number"].apply(list)

rows = []
for spelling in sorted(man["consignee"].unique()):
    k = name_key(spelling)
    if k in by_key.index:
        found = by_key[k]
        rows.append((spelling, found[0] if len(found) == 1 else None, "exact" if len(found) == 1 else "ambiguous"))
    elif without_form(k) == k and k in by_base.index:
        found = by_base[k]
        rows.append((spelling, found[0] if len(found) == 1 else None, "without legal form" if len(found) == 1 else "ambiguous"))
    else:
        rows.append((spelling, None, "none"))

matches = pd.DataFrame(rows, columns=["consignee", "register_number", "status"])

n_per_spelling = man["consignee"].value_counts()
matches_n = matches.assign(n=matches["consignee"].map(n_per_spelling))
status_counts = (matches_n.groupby("status")
                          .agg(n_spellings=("consignee", "size"), n_containers=("n", "sum"))
                          .reset_index())
print(status_counts)
print(matches[matches["status"] == "none"].head(10))
```

## Check

```python
c.has("name_key", "callable")
for raw, want in [("Ankerpunt Autobedrijf B.V. (VELDHAVEN)", "ANKERPUNT AUTOBEDRIJF BV"),
                  ("HAVENZICHT IMPORT AND EXPORT B.V", "HAVENZICHT IMPORT & EXPORT BV"),
                  ("Havenzicht Import  &Export", "HAVENZICHT IMPORT & EXPORT"),
                  ("Baken Bouw V.O.F.", "BAKEN BOUW VOF")]:
    try:
        got = U["name_key"](raw)
    except Exception as e:
        got = f"error: {type(e).__name__}"
    c.ok(got == want, f"name_key({raw!r}) is {want!r}.", f"name_key({raw!r}) gives {got!r}; expected {want!r}.", "value")
c.frame("matches", cols=["consignee", "register_number", "status"])
c.frame("status_counts")
```

## Wrong: legal form always ignored

```python
import re
import pandas as pd
man = pd.read_csv("data/manifests.csv", dtype=str)
reg = pd.read_csv("data/company_register.csv", dtype=str)
def name_key(name):
    s = re.sub(r"\(.*?\)", " ", name.upper())
    s = re.sub(r"\bAND\b", "&", s).replace("&", " & ").replace(".", "")
    s = re.sub(r"[^A-Z0-9& ]", " ", s)
    return " ".join(s.split())
def base(k):
    w = k.split()
    while w and w[-1] in {"BV", "VOF", "NV"}:
        w = w[:-1]
    return " ".join(w)
reg["base"] = reg["name"].map(name_key).map(base)
first = reg.drop_duplicates("base").set_index("base")["register_number"]
rows = []
for sp in sorted(man["consignee"].unique()):
    b = base(name_key(sp))
    rows.append((sp, first.get(b), "exact" if b in first.index else "none"))
matches = pd.DataFrame(rows, columns=["consignee", "register_number", "status"])
mn = matches.assign(n=matches["consignee"].map(man["consignee"].value_counts()))
status_counts = mn.groupby("status").agg(n_spellings=("consignee", "size"), n_containers=("n", "sum")).reset_index()
```

## Wrong: brackets kept

```python
import re
import pandas as pd
man = pd.read_csv("data/manifests.csv", dtype=str)
reg = pd.read_csv("data/company_register.csv", dtype=str)
def name_key(name):
    s = re.sub(r"\bAND\b", "&", name.upper()).replace("&", " & ").replace(".", "")
    s = re.sub(r"[^A-Z0-9& ]", " ", s)
    return " ".join(s.split())
def base(k):
    w = k.split()
    while w and w[-1] in {"BV", "VOF", "NV"}:
        w = w[:-1]
    return " ".join(w)
reg["key"] = reg["name"].map(name_key); reg["base"] = reg["key"].map(base)
bk = reg.groupby("key")["register_number"].apply(list); bb = reg.groupby("base")["register_number"].apply(list)
rows = []
for sp in sorted(man["consignee"].unique()):
    k = name_key(sp)
    if k in bk.index:
        f = bk[k]; rows.append((sp, f[0] if len(f) == 1 else None, "exact" if len(f) == 1 else "ambiguous"))
    elif base(k) == k and k in bb.index:
        f = bb[k]; rows.append((sp, f[0] if len(f) == 1 else None, "without legal form" if len(f) == 1 else "ambiguous"))
    else:
        rows.append((sp, None, "none"))
matches = pd.DataFrame(rows, columns=["consignee", "register_number", "status"])
mn = matches.assign(n=matches["consignee"].map(man["consignee"].value_counts()))
status_counts = mn.groupby("status").agg(n_spellings=("consignee", "size"), n_containers=("n", "sum")).reset_index()
```

## Hints

1. Build the key step by step and test each step on the four examples in the task. `re.sub(r"\(.*?\)", " ", s)` removes text in brackets; `re.sub(r"\bAND\b", "&", s)` replaces only the whole word.
2. Compute the key (and the key without legal form) for every company in the register once. `reg.groupby("key")["register_number"].apply(list)` gives, per key, all companies that have it.
3. Loop over the distinct spellings (`man["consignee"].unique()`) and apply the rules in order. Collect tuples in a list, then make a DataFrame.

## Explanation

The first wrong answer is the tempting shortcut: drop the legal form everywhere and match on what is left. But `Ankerpunt Bouw` (a sole trader) and `Ankerpunt Bouw V.O.F.` (a partnership) are **different companies**, and the shortcut quietly assigns the containers of one to the other. Over-matching is worse than under-matching, because nobody goes looking for errors in links that were made.

Hence the explicit `ambiguous` status: a spelling that fits two companies is reported, not resolved by guessing. And `\bAND\b` matters: there is no such name in this register, but without the word boundaries a company called `Strand Landbouw` would become `STR & L & BOUW`.

About 900 spellings are still unmatched. Most are typing errors (`Autoberdijf`, `Imoprt`). Matching those needs a similarity measure and a threshold, which brings its own risks. That is a later exercise.
