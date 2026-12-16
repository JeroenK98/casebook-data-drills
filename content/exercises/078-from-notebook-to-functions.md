---
id: 78
title: From notebook to functions
type: build
lang: python
week: 16
phase: 6
data: [cdr_provider_b.csv]
skills: [functions, parameters, docstrings, no hidden globals]
minutes: 35
---
## Task

Phase VI is casework, and the habits that make casework reliable. The first habit: code you will run again goes into **functions**, with parameters instead of hard-coded values and a docstring that says what goes in and what comes out.

Write two functions.

1. `read_provider_b(path)`: reads provider B's export at `path` and returns one row per event, **duplicates removed**, with the columns `target`, `other`, `direction` (`"out"` or `"in"`), `start_local` (Dutch local time, without time zone), `duration_s` (int), `event_type` (`voice`, `sms` or `data`), `cell_id` (int) and `imei`. Numbers in international form, `+31...`, as in "Three providers, one table".
2. `night_share(calls, start_hour=0, end_hour=5)`: takes a table like the one above and returns, per `target`, the number of voice and sms events `n`, the number whose local hour is at least `start_hour` and below `end_hour` (`n_night`), and `share` = `n_night / n` rounded to 3 decimals; sorted by `share` from high to low, then `target`. The data events are left out.

Both functions need a docstring. Neither may use variables from outside the function: the checks call them with their own arguments.

## Starter

```python
import pandas as pd


def read_provider_b(path):
    """..."""
    ...


def night_share(calls, start_hour=0, end_hour=5):
    """..."""
    ...


calls_b = read_provider_b("data/cdr_provider_b.csv")
print(night_share(calls_b).head())
```

## Solution

```python
import pandas as pd


def _e164(number):
    """'0031612345678', '31612345678', '0612345678' or '+31 6 12345678' -> '+31612345678'."""
    if pd.isna(number) or str(number).strip() == "":
        return None
    digits = "".join(ch for ch in str(number) if ch.isdigit())
    if digits.startswith("00"):
        digits = digits[2:]
    elif digits.startswith("0"):
        digits = "31" + digits[1:]
    return "+" + digits


def read_provider_b(path):
    """Read provider B's semicolon-separated export.

    Returns one row per event (duplicate deliveries removed) with columns target, other,
    direction ('out'/'in'), start_local (naive Dutch local time), duration_s, event_type,
    cell_id and imei. Numbers are in +31 form.
    """
    b = pd.read_csv(path, sep=";", dtype=str).drop_duplicates()
    start = pd.to_datetime(b["START_UTC"], utc=True)
    end = pd.to_datetime(b["END_UTC"], utc=True)
    out = b["DIRECTION"] == "O"
    return pd.DataFrame({
        "target": b["TARGET_MSISDN"].map(_e164),
        "other": b["B_NR"].where(out, b["A_NR"]).map(_e164),
        "direction": out.map({True: "out", False: "in"}),
        "start_local": start.dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None),
        "duration_s": (end - start).dt.total_seconds().astype(int),
        "event_type": b["TYPE"].map({"MOC/MTC": "voice", "SMS": "sms", "GPRS": "data"}),
        "cell_id": b["CELL_START"].astype(int),
        "imei": b["IMEI"],
    }).reset_index(drop=True)


def night_share(calls, start_hour=0, end_hour=5):
    """Share of each target's voice and sms events with a local hour in [start_hour, end_hour).

    Returns columns target, n, n_night, share (3 decimals), sorted by share (high first), then target.
    """
    ev = calls[calls["event_type"].isin(["voice", "sms"])]
    hour = ev["start_local"].dt.hour
    night = (hour >= start_hour) & (hour < end_hour)
    res = (ev.assign(night=night).groupby("target")
             .agg(n=("night", "size"), n_night=("night", "sum")).reset_index())
    res["share"] = (res["n_night"] / res["n"]).round(3)
    return res.sort_values(["share", "target"], ascending=[False, True]).reset_index(drop=True)


calls_b = read_provider_b("data/cdr_provider_b.csv")
print(night_share(calls_b).head())
```

## Check

```python
for fn in ("read_provider_b", "night_share"):
    f = U.get(fn)
    c.ok(callable(f), f"`{fn}` is a function.", f"Define a function `{fn}`.", "type")
    c.ok(callable(f) and bool((f.__doc__ or "").strip()) and "..." != (f.__doc__ or "").strip(),
         f"`{fn}` has a docstring.", f"Give `{fn}` a docstring that says what it takes and returns.", "doc")
if callable(U.get("read_provider_b")) and callable(U.get("night_share")):
    try:
        U["read_provider_b(path)"] = U["read_provider_b"]("data/cdr_provider_b.csv")
        S["read_provider_b(path)"] = S["read_provider_b"]("data/cdr_provider_b.csv")
        c.frame("read_provider_b(path)", order=True, rows_msg="One row per event: provider B delivered part of its data twice.")
        U["night_share(calls)"] = U["night_share"](S["read_provider_b(path)"])
        S["night_share(calls)"] = S["night_share"](S["read_provider_b(path)"])
        c.frame("night_share(calls)", order=True, tol=1e-3)
        U["night_share(calls, 22, 24)"] = U["night_share"](S["read_provider_b(path)"], 22, 24)
        S["night_share(calls, 22, 24)"] = S["night_share"](S["read_provider_b(path)"], 22, 24)
        c.frame("night_share(calls, 22, 24)", order=True, tol=1e-3, rows_msg="Use the parameters, not fixed hours.")
    except Exception as e:
        c.fail(f"Calling your functions raised {type(e).__name__}: {e}", "error")
```

## Wrong: hours fixed inside the function

```python
import pandas as pd
def read_provider_b(path):
    """Provider B as a table."""
    b = pd.read_csv(path, sep=";", dtype=str).drop_duplicates()
    s = pd.to_datetime(b["START_UTC"], utc=True); e = pd.to_datetime(b["END_UTC"], utc=True); o = b["DIRECTION"] == "O"
    f = lambda x: None if pd.isna(x) else "+31" + "".join(ch for ch in x if ch.isdigit())[-9:]
    return pd.DataFrame({"target": b["TARGET_MSISDN"].map(f), "other": b["B_NR"].where(o, b["A_NR"]).map(f), "direction": o.map({True: "out", False: "in"}),
                         "start_local": s.dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None), "duration_s": (e - s).dt.total_seconds().astype(int),
                         "event_type": b["TYPE"].map({"MOC/MTC": "voice", "SMS": "sms", "GPRS": "data"}), "cell_id": b["CELL_START"].astype(int), "imei": b["IMEI"]}).reset_index(drop=True)
def night_share(calls, start_hour=0, end_hour=5):
    """Night share per target."""
    ev = calls[calls["event_type"].isin(["voice", "sms"])]
    h = ev["start_local"].dt.hour
    r = ev.assign(night=(h < 5)).groupby("target").agg(n=("night", "size"), n_night=("night", "sum")).reset_index()
    r["share"] = (r["n_night"] / r["n"]).round(3)
    return r.sort_values(["share", "target"], ascending=[False, True]).reset_index(drop=True)
```

## Wrong: duplicates kept

```python
import pandas as pd
def read_provider_b(path):
    """Provider B as a table."""
    b = pd.read_csv(path, sep=";", dtype=str)
    s = pd.to_datetime(b["START_UTC"], utc=True); e = pd.to_datetime(b["END_UTC"], utc=True); o = b["DIRECTION"] == "O"
    f = lambda x: None if pd.isna(x) else "+31" + "".join(ch for ch in x if ch.isdigit())[-9:]
    return pd.DataFrame({"target": b["TARGET_MSISDN"].map(f), "other": b["B_NR"].where(o, b["A_NR"]).map(f), "direction": o.map({True: "out", False: "in"}),
                         "start_local": s.dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None), "duration_s": (e - s).dt.total_seconds().astype(int),
                         "event_type": b["TYPE"].map({"MOC/MTC": "voice", "SMS": "sms", "GPRS": "data"}), "cell_id": b["CELL_START"].astype(int), "imei": b["IMEI"]}).reset_index(drop=True)
def night_share(calls, start_hour=0, end_hour=5):
    """Night share per target."""
    ev = calls[calls["event_type"].isin(["voice", "sms"])]
    h = ev["start_local"].dt.hour
    r = ev.assign(night=(h >= start_hour) & (h < end_hour)).groupby("target").agg(n=("night", "size"), n_night=("night", "sum")).reset_index()
    r["share"] = (r["n_night"] / r["n"]).round(3)
    return r.sort_values(["share", "target"], ascending=[False, True]).reset_index(drop=True)
```

## Hints

1. Start from your code of "Three providers, one table" and "Clock change", and replace every fixed value (the file name, the hours) by a parameter.
2. A docstring is a string on the first line of the function body, in triple quotes.
3. Test a function by calling it with other arguments than the ones you wrote it for.

## Explanation

A notebook cell that works once is not yet a tool. Turning it into a function forces three decisions: what goes in (parameters), what comes out (a documented table), and what the function may not do (read variables that happen to exist in your session). The first wrong answer is the classic: the parameters are there, but the body still uses the number 5. It works for the case you tested, and silently gives the wrong answer for any other.

A colleague who receives your function should be able to use it from the docstring alone. If you cannot write the docstring in three lines, the function probably does too much.
