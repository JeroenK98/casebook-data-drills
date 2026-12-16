---
id: 24
title: Three providers, one table
type: build
lang: python
week: 5
phase: 2
data: [cdr_provider_a.csv, cdr_provider_b.csv, cdr_provider_c.xlsx]
skills: [harmonising schemas, concat, time zones, normalising]
minutes: 40
---
## New

`.astype(str)` converts a column to another type (here: text). `Series.where(condition, other)` keeps a value where the condition is true and puts `other` elsewhere:

```python
reads["confidence"].astype(str)
reads["plate_read"].where(reads["confidence"] >= 0.8, None)   # low confidence -> empty
```

Combining sources means making them alike first: the same column names, the same types, the same way of writing a phone number and the same time zone. Only then `pd.concat` them.

## Task

This is the longest exercise so far, and one you will reuse: bring the three providers' records together in **one table with one schema**. Take your time; it may take two sessions.

Build a DataFrame `calls` with these columns:

| column | content |
| --- | --- |
| `provider` | `A`, `B` or `C` |
| `target` | requested number, E.164 (`+316...`) |
| `other` | the other party, E.164; `None`/`NaN` for data sessions |
| `direction` | `out` or `in`, seen from the target |
| `start_local` | start time as a naive datetime in Dutch local time |
| `duration_s` | integer |
| `event_type` | `voice`, `sms` or `data` |
| `cell_id` | integer |

Keep every row for now, including any duplicates; the next exercise deals with those.

Then define:

- `summary`: `calls.groupby(["provider", "direction", "event_type"]).size().reset_index(name="n")`;
- `n_others`: the number of different `other` numbers in `calls`;
- `n_night_b`: the number of provider B events with a local start hour from 0 to 5.

## Starter

```python
import pandas as pd


def normalise(number):
    # copy your function from the exercise "One number, five spellings"
    ...


a = pd.read_csv("data/cdr_provider_a.csv", dtype={"target": str, "a_number": str, "b_number": str, "imei": str})
b = pd.read_csv("data/cdr_provider_b.csv", sep=";", dtype=str)
c = pd.read_excel("data/cdr_provider_c.xlsx", skiprows=4, dtype=str)

calls = ...
summary = ...
n_others = ...
n_night_b = ...
```

## Solution

```python
import pandas as pd


def normalise(number):
    if not isinstance(number, str) or number.strip() == "":
        return None
    n = number.strip().replace(" ", "")
    if n.startswith("+"):
        return n
    if n.startswith("00"):
        return "+" + n[2:]
    if n.startswith("0"):
        return "+31" + n[1:]
    if n.startswith("31"):
        return "+" + n
    return n


# --- provider A: local time, a/b numbers
a = pd.read_csv("data/cdr_provider_a.csv", dtype={"target": str, "a_number": str, "b_number": str, "imei": str})
out = a["a_number"] == a["target"]
A = pd.DataFrame({
    "provider": "A",
    "target": a["target"],
    "other": a["b_number"].where(out, a["a_number"]),
    "direction": out.map({True: "out", False: "in"}),
    "start_local": pd.to_datetime(a["start_local"]),
    "duration_s": a["duration_s"].astype(int),
    "event_type": a["event_type"],
    "cell_id": a["cell_id"].astype(int),
})

# --- provider B: UTC, numbers in several notations
b = pd.read_csv("data/cdr_provider_b.csv", sep=";", dtype=str)
start = pd.to_datetime(b["START_UTC"], utc=True)
end = pd.to_datetime(b["END_UTC"], utc=True)
outb = b["DIRECTION"] == "O"
B = pd.DataFrame({
    "provider": "B",
    "target": b["TARGET_MSISDN"].map(normalise),
    "other": b["B_NR"].where(outb, b["A_NR"]).map(normalise),
    "direction": outb.map({True: "out", False: "in"}),
    "start_local": start.dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None),
    "duration_s": (end - start).dt.total_seconds().astype(int),
    "event_type": b["TYPE"].map({"MOC/MTC": "voice", "SMS": "sms", "GPRS": "data"}),
    "cell_id": b["CELL_START"].astype(int),
})

# --- provider C: Excel, Dutch, the other number stored as a number
c = pd.read_excel("data/cdr_provider_c.xlsx", skiprows=4, dtype=str)
c = c[c["Datum"].notna()]
other_c = c["Andere partij"].str.replace(r"\.0$", "", regex=True)
C = pd.DataFrame({
    "provider": "C",
    "target": c["Doelnummer"].map(normalise),
    "other": ("+31" + other_c).where(other_c.notna()),
    "direction": c["Richting"].map({"uitgaand": "out", "inkomend": "in"}),
    "start_local": pd.to_datetime(c["Datum"] + " " + c["Tijd"], format="%d-%m-%Y %H:%M:%S"),
    "duration_s": c["Duur (sec)"].astype(int),
    "event_type": c["Soort"].map({"spraak": "voice", "sms": "sms", "data": "data"}),
    "cell_id": c["Celid"].astype(int),
})

calls = pd.concat([A, B, C], ignore_index=True)
summary = calls.groupby(["provider", "direction", "event_type"]).size().reset_index(name="n")
n_others = calls["other"].nunique()
n_night_b = int((calls[calls["provider"] == "B"]["start_local"].dt.hour < 6).sum())
print(summary)
print(n_others, n_night_b)
```

## Check

```python
c.has("calls", "frame")
missing = [x for x in ["provider", "target", "other", "direction", "start_local", "duration_s", "event_type", "cell_id"] if x not in U["calls"].columns]
c.ok(not missing, "`calls` has all eight columns.", f"`calls` is missing: {missing}.", "columns")
c.frame("summary", rows_msg="Check the direction and the event type mapping of each provider.")
c.value("n_others", msg="Is every `other` number in E.164 form? Look closely at provider C.")
c.value("n_night_b", msg="Provider B is in UTC; convert to Dutch time first.")
```

## Wrong: provider B left in UTC

```python
import pandas as pd
def normalise(n):
    if not isinstance(n, str) or not n.strip(): return None
    n = n.strip()
    if n.startswith("+"): return n
    if n.startswith("00"): return "+" + n[2:]
    if n.startswith("0"): return "+31" + n[1:]
    return "+" + n
a = pd.read_csv("data/cdr_provider_a.csv", dtype=str)
o = a["a_number"] == a["target"]
A = pd.DataFrame({"provider": "A", "target": a["target"], "other": a["b_number"].where(o, a["a_number"]), "direction": o.map({True: "out", False: "in"}), "start_local": pd.to_datetime(a["start_local"]), "duration_s": a["duration_s"].astype(int), "event_type": a["event_type"], "cell_id": a["cell_id"].astype(int)})
b = pd.read_csv("data/cdr_provider_b.csv", sep=";", dtype=str)
s = pd.to_datetime(b["START_UTC"].str.replace("Z", "")); e = pd.to_datetime(b["END_UTC"].str.replace("Z", ""))
ob = b["DIRECTION"] == "O"
B = pd.DataFrame({"provider": "B", "target": b["TARGET_MSISDN"].map(normalise), "other": b["B_NR"].where(ob, b["A_NR"]).map(normalise), "direction": ob.map({True: "out", False: "in"}), "start_local": s, "duration_s": (e - s).dt.total_seconds().astype(int), "event_type": b["TYPE"].map({"MOC/MTC": "voice", "SMS": "sms", "GPRS": "data"}), "cell_id": b["CELL_START"].astype(int)})
c = pd.read_excel("data/cdr_provider_c.xlsx", skiprows=4, dtype=str); c = c[c["Datum"].notna()]
oc = c["Andere partij"].str.replace(r"\.0$", "", regex=True)
C = pd.DataFrame({"provider": "C", "target": c["Doelnummer"].map(normalise), "other": ("+31" + oc).where(oc.notna()), "direction": c["Richting"].map({"uitgaand": "out", "inkomend": "in"}), "start_local": pd.to_datetime(c["Datum"] + " " + c["Tijd"], format="%d-%m-%Y %H:%M:%S"), "duration_s": c["Duur (sec)"].astype(int), "event_type": c["Soort"].map({"spraak": "voice", "sms": "sms", "data": "data"}), "cell_id": c["Celid"].astype(int)})
calls = pd.concat([A, B, C], ignore_index=True)
summary = calls.groupby(["provider", "direction", "event_type"]).size().reset_index(name="n")
n_others = calls["other"].nunique()
n_night_b = int((calls[calls["provider"] == "B"]["start_local"].dt.hour < 6).sum())
```

## Wrong: provider C numbers without their zero

```python
import pandas as pd
def normalise(n):
    if not isinstance(n, str) or not n.strip(): return None
    n = n.strip()
    if n.startswith("+"): return n
    if n.startswith("00"): return "+" + n[2:]
    if n.startswith("0"): return "+31" + n[1:]
    return "+" + n
a = pd.read_csv("data/cdr_provider_a.csv", dtype=str)
o = a["a_number"] == a["target"]
A = pd.DataFrame({"provider": "A", "target": a["target"], "other": a["b_number"].where(o, a["a_number"]), "direction": o.map({True: "out", False: "in"}), "start_local": pd.to_datetime(a["start_local"]), "duration_s": a["duration_s"].astype(int), "event_type": a["event_type"], "cell_id": a["cell_id"].astype(int)})
b = pd.read_csv("data/cdr_provider_b.csv", sep=";", dtype=str)
s = pd.to_datetime(b["START_UTC"], utc=True); e = pd.to_datetime(b["END_UTC"], utc=True)
ob = b["DIRECTION"] == "O"
B = pd.DataFrame({"provider": "B", "target": b["TARGET_MSISDN"].map(normalise), "other": b["B_NR"].where(ob, b["A_NR"]).map(normalise), "direction": ob.map({True: "out", False: "in"}), "start_local": s.dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None), "duration_s": (e - s).dt.total_seconds().astype(int), "event_type": b["TYPE"].map({"MOC/MTC": "voice", "SMS": "sms", "GPRS": "data"}), "cell_id": b["CELL_START"].astype(int)})
c = pd.read_excel("data/cdr_provider_c.xlsx", skiprows=4, dtype=str); c = c[c["Datum"].notna()]
C = pd.DataFrame({"provider": "C", "target": c["Doelnummer"].map(normalise), "other": c["Andere partij"].map(normalise), "direction": c["Richting"].map({"uitgaand": "out", "inkomend": "in"}), "start_local": pd.to_datetime(c["Datum"] + " " + c["Tijd"], format="%d-%m-%Y %H:%M:%S"), "duration_s": c["Duur (sec)"].astype(int), "event_type": c["Soort"].map({"spraak": "voice", "sms": "sms", "data": "data"}), "cell_id": c["Celid"].astype(int)})
calls = pd.concat([A, B, C], ignore_index=True)
summary = calls.groupby(["provider", "direction", "event_type"]).size().reset_index(name="n")
n_others = calls["other"].nunique()
n_night_b = int((calls[calls["provider"] == "B"]["start_local"].dt.hour < 6).sum())
```

## Hints

1. Build one small DataFrame per provider with exactly the eight columns, then `pd.concat([A, B, C], ignore_index=True)`.
2. Direction: in A, the target is the `a_number` when it calls out. B has a `DIRECTION` column; C has `Richting`. The *other* party is the B-number for outgoing events and the A-number for incoming ones: `col_b.where(is_out, col_a)`.
3. Provider B: `pd.to_datetime(..., utc=True).dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None)` gives naive local time. Provider C: `Andere partij` lost its leading zero, so `"+31" + value`.

## Explanation

Harmonising is mostly bookkeeping, and every line is a chance for a quiet error: a direction flipped, an hour shifted, a zero lost. That is why the checks look at summaries from several angles (counts per direction and type, distinct numbers, night-time events) rather than at one total, which might come out right by accident.

Two decisions here deserve a sentence in any analysis note. All times are now naive Dutch local time, which is what people read and what the chat exports use, but which means durations over the March clock change must be computed with care ("The night the clock changed"). And duplicates have been kept, because removing them is a decision of its own.

Keep this code. Later exercises start from the same combined table.
