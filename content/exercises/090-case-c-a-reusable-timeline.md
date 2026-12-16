---
id: 90
title: "Case C, day 3: a reusable timeline"
type: build
lang: python
week: 18
phase: 6
case: C
day: 3
data: [cdr_provider_a.csv, cdr_provider_b.csv, cdr_provider_c.xlsx, cell_dump_vct.csv]
skills: [functions for colleagues, parameters, validation of input]
minutes: 40
---
## New

**f-strings** put values into text: `f"{n} reads at {camera}"`. **raise** stops a function with an error message when its input makes no sense, instead of returning a wrong answer quietly:

```python
def window(start, end):
    if end <= start:
        raise ValueError(f"end {end} is not after start {start}")
```

## Task

A colleague wants to build timelines for other numbers and nights without reading your code. Write a function

```python
timeline(numbers, start, end, data="data")
```

that returns one table with all events of the given numbers from **two sources**, from `start` up to (not including) `end` (local time, given as text like `"2026-04-16 22:00"` or as a `Timestamp`):

| `source` | from | `number` | `other` | `detail` |
| --- | --- | --- | --- | --- |
| `cdr` | `load_calls(data)` (from `casebook`), rows where `target` is one of the numbers | `target` | `other` (empty for data) | `event_type direction cell cell_id`, for example `voice out cell 31003` |
| `dump` | `{data}/cell_dump_vct.csv`, rows where `msisdn` is one of the numbers | `msisdn` | empty | `event_type cell cell_id` |

Columns `time` (datetime), `source`, `number`, `other`, `detail`, sorted by `time`, then `source`, then `number`, with a fresh index. Two more rules:

- If `numbers` is a single string, treat it as a list of one number.
- If `end` is not after `start`, raise a `ValueError`.

The function needs a docstring. The checks call it with their own arguments.

## Starter

```python
import pandas as pd
from casebook import load_calls


def timeline(numbers, start, end, data="data"):
    """..."""
    ...


print(timeline("+31605829129", "2026-04-16 22:00", "2026-04-17 06:00"))
```

## Solution

```python
import pandas as pd
from casebook import load_calls


def timeline(numbers, start, end, data="data"):
    """All events of `numbers` between `start` (inclusive) and `end` (exclusive), local time.

    Sources: the providers' call records (source 'cdr') and the terminal cell dump ('dump').
    `numbers` is one number or a list, in +31 form. Returns columns time, source, number,
    other, detail, sorted by time, source, number. Raises ValueError if end <= start.
    """
    if isinstance(numbers, str):
        numbers = [numbers]
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    if end <= start:
        raise ValueError("end must be after start")

    calls = load_calls(data)
    c = calls[calls["target"].isin(numbers)]
    cdr = pd.DataFrame({
        "time": c["start_local"], "source": "cdr", "number": c["target"], "other": c["other"],
        "detail": c["event_type"] + " " + c["direction"] + " cell " + c["cell_id"].astype(str),
    })

    d = pd.read_csv(f"{data}/cell_dump_vct.csv", dtype=str)
    d = d[d["msisdn"].isin(numbers)]
    dump = pd.DataFrame({
        "time": pd.to_datetime(d["timestamp"]), "source": "dump", "number": d["msisdn"], "other": None,
        "detail": d["event_type"] + " cell " + d["cell_id"],
    })

    out = pd.concat([cdr, dump], ignore_index=True)
    out = out[(out["time"] >= start) & (out["time"] < end)]
    return out.sort_values(["time", "source", "number"]).reset_index(drop=True)


print(timeline("+31605829129", "2026-04-16 22:00", "2026-04-17 06:00"))
```

## Check

```python
f = U.get("timeline")
c.ok(callable(f), "`timeline` is a function.", "Define a function `timeline`.", "type")
c.ok(callable(f) and len((f.__doc__ or "").strip()) > 20, "`timeline` has a docstring.", "Give `timeline` a docstring a colleague can use.", "doc")
if callable(f):
    cases = [
        ("timeline('+31605829129', '2026-04-16 22:00', '2026-04-17 06:00')", ("+31605829129", "2026-04-16 22:00", "2026-04-17 06:00")),
        ("timeline([driver, prepaid], 26 March night)", (["+31605966051", "+31609211668"], "2026-03-26 22:00", "2026-03-27 06:00")),
        ("timeline(three numbers, a whole day)", (["+31609188509", "+31607844159", "+31605681757"], pd.Timestamp("2026-05-12"), pd.Timestamp("2026-05-13"))),
        ("timeline('+31605829129', '2026-04-17 01:00', '2026-04-17 01:33:30')", ("+31605829129", "2026-04-17 01:00", "2026-04-17 01:33:30")),
    ]
    for label, args in cases:
        try:
            U[label] = f(*args)
            S[label] = S["timeline"](*args)
            c.frame(label, order=True)
        except Exception as e:
            c.fail(f"`{label}` raised {type(e).__name__}: {e}", "error")
    try:
        f("+31605829129", "2026-04-17", "2026-04-16")
        c.fail("`timeline` with `end` before `start` should raise a ValueError.", "value")
    except ValueError:
        c.ok(True, "`end` before `start` raises a ValueError.", "", "value")
    except Exception as e:
        c.fail(f"`end` before `start` raised {type(e).__name__}, not ValueError.", "value")
```

## Wrong: end included

```python
import pandas as pd
from casebook import load_calls
def timeline(numbers, start, end, data="data"):
    """Events of the numbers between start and end, from call records and the cell dump."""
    if isinstance(numbers, str):
        numbers = [numbers]
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    if end <= start:
        raise ValueError("end must be after start")
    calls = load_calls(data)
    c = calls[calls["target"].isin(numbers)]
    cdr = pd.DataFrame({"time": c["start_local"], "source": "cdr", "number": c["target"], "other": c["other"], "detail": c["event_type"] + " " + c["direction"] + " cell " + c["cell_id"].astype(str)})
    d = pd.read_csv(f"{data}/cell_dump_vct.csv", dtype=str)
    d = d[d["msisdn"].isin(numbers)]
    dump = pd.DataFrame({"time": pd.to_datetime(d["timestamp"]), "source": "dump", "number": d["msisdn"], "other": None, "detail": d["event_type"] + " cell " + d["cell_id"]})
    o = pd.concat([cdr, dump], ignore_index=True)
    o = o[(o["time"] >= start) & (o["time"] <= end + pd.Timedelta("1min"))]
    return o.sort_values(["time", "source", "number"]).reset_index(drop=True)
```

## Wrong: a single number taken letter by letter

```python
import pandas as pd
from casebook import load_calls
def timeline(numbers, start, end, data="data"):
    """Events of the numbers between start and end, from call records and the cell dump."""
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    if end <= start:
        raise ValueError("end must be after start")
    numbers = list(numbers)
    calls = load_calls(data)
    c = calls[calls["target"].isin(numbers)]
    cdr = pd.DataFrame({"time": c["start_local"], "source": "cdr", "number": c["target"], "other": c["other"], "detail": c["event_type"] + " " + c["direction"] + " cell " + c["cell_id"].astype(str)})
    d = pd.read_csv(f"{data}/cell_dump_vct.csv", dtype=str)
    d = d[d["msisdn"].isin(numbers)]
    dump = pd.DataFrame({"time": pd.to_datetime(d["timestamp"]), "source": "dump", "number": d["msisdn"], "other": None, "detail": d["event_type"] + " cell " + d["cell_id"]})
    o = pd.concat([cdr, dump], ignore_index=True)
    o = o[(o["time"] >= start) & (o["time"] < end)]
    return o.sort_values(["time", "source", "number"]).reset_index(drop=True)
```

## Hints

1. `isinstance(numbers, str)` tells a single number from a list. `list("+316...")` would give a list of characters.
2. `pd.Timestamp(x)` accepts both text and a `Timestamp`, so convert `start` and `end` at the top.
3. `raise ValueError("...")` stops the function with a clear message.

## Explanation

A function for colleagues needs more care than one for yourself. They will call it with a single number instead of a list, with dates as text, with the arguments the wrong way round. Each of those should either work or fail loudly. A function that silently returns an empty table when `end` comes before `start` will cost someone an afternoon.

The second wrong answer shows why: `list("+31605829129")` is a list of twelve characters, and `isin` then finds nothing. The result is an empty table and no error.
