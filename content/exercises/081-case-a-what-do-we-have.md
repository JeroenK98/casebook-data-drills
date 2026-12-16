---
id: 81
title: "Case A, day 1: what do we have?"
type: build
lang: python
week: 16
phase: 6
case: A
day: 1
data: [terminal_events.csv, badge_access.csv, anpr_reads.csv, cell_dump_vct.csv, gps_tracker.csv, cdr_provider_b.csv]
skills: [inventory of sources, time zones, windows]
minutes: 35
---
## Task

Read the briefing of Case A in *Case Files* first.

The window of interest is **16 April 2026, 22:00 up to (not including) 17 April 2026, 06:00, Dutch local time.** Before analysing anything, make an inventory: for each source, how many rows fall in the window, and from when to when?

| source | file | time column | clock |
| --- | --- | --- | --- |
| `terminal_events` | `terminal_events.csv` | `timestamp` | local |
| `badge_access_vct` | `badge_access.csv`, only readers starting with `VCT` | `timestamp` | local |
| `anpr_reads` | `anpr_reads.csv` | `timestamp` | local |
| `cell_dump` | `cell_dump_vct.csv` | `timestamp` | local |
| `gps_tracker` | `gps_tracker.csv` | `timestamp_utc` | UTC |
| `cdr_provider_b` | `cdr_provider_b.csv` (`;`, rows as delivered) | `START_UTC` | UTC |

Define `inventory`: one row per source, in the order of the table, with columns `source`, `clock`, `rows` (rows in the window), `first` and `last` (the earliest and latest time in the window, **in local time**, as text `yyyy-mm-dd HH:MM:SS`).

## Starter

```python
import pandas as pd

W0 = pd.Timestamp("2026-04-16 22:00")
W1 = pd.Timestamp("2026-04-17 06:00")

SOURCES = [
    ("terminal_events", "data/terminal_events.csv", ",", "timestamp", "local"),
    ("badge_access_vct", "data/badge_access.csv", ",", "timestamp", "local"),
    ("anpr_reads", "data/anpr_reads.csv", ",", "timestamp", "local"),
    ("cell_dump", "data/cell_dump_vct.csv", ",", "timestamp", "local"),
    ("gps_tracker", "data/gps_tracker.csv", ",", "timestamp_utc", "UTC"),
    ("cdr_provider_b", "data/cdr_provider_b.csv", ";", "START_UTC", "UTC"),
]

inventory = ...
```

## Solution

```python
import pandas as pd

W0 = pd.Timestamp("2026-04-16 22:00")
W1 = pd.Timestamp("2026-04-17 06:00")

SOURCES = [
    ("terminal_events", "data/terminal_events.csv", ",", "timestamp", "local"),
    ("badge_access_vct", "data/badge_access.csv", ",", "timestamp", "local"),
    ("anpr_reads", "data/anpr_reads.csv", ",", "timestamp", "local"),
    ("cell_dump", "data/cell_dump_vct.csv", ",", "timestamp", "local"),
    ("gps_tracker", "data/gps_tracker.csv", ",", "timestamp_utc", "UTC"),
    ("cdr_provider_b", "data/cdr_provider_b.csv", ";", "START_UTC", "UTC"),
]


def to_local(values, clock):
    """Parse times; convert UTC to naive Dutch local time."""
    if clock == "UTC":
        return pd.to_datetime(values, utc=True).dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None)
    return pd.to_datetime(values)


rows = []
for name, path, sep, col, clock in SOURCES:
    df = pd.read_csv(path, sep=sep, dtype=str)
    if name == "badge_access_vct":
        df = df[df["reader"].str.startswith("VCT")]
    t = to_local(df[col], clock)
    t = t[(t >= W0) & (t < W1)]
    rows.append((name, clock, len(t), t.min().strftime("%Y-%m-%d %H:%M:%S"), t.max().strftime("%Y-%m-%d %H:%M:%S")))

inventory = pd.DataFrame(rows, columns=["source", "clock", "rows", "first", "last"])
print(inventory)
```

## Check

```python
c.frame("inventory", order=True, rows_msg="One row per source, in the order of the table.")
```

## Wrong: UTC sources not converted

```python
import pandas as pd
W0, W1 = pd.Timestamp("2026-04-16 22:00"), pd.Timestamp("2026-04-17 06:00")
S_ = [("terminal_events", "data/terminal_events.csv", ",", "timestamp", "local"), ("badge_access_vct", "data/badge_access.csv", ",", "timestamp", "local"),
      ("anpr_reads", "data/anpr_reads.csv", ",", "timestamp", "local"), ("cell_dump", "data/cell_dump_vct.csv", ",", "timestamp", "local"),
      ("gps_tracker", "data/gps_tracker.csv", ",", "timestamp_utc", "UTC"), ("cdr_provider_b", "data/cdr_provider_b.csv", ";", "START_UTC", "UTC")]
rows = []
for name, path, sep, col, clock in S_:
    df = pd.read_csv(path, sep=sep, dtype=str)
    if name == "badge_access_vct":
        df = df[df["reader"].str.startswith("VCT")]
    t = pd.to_datetime(df[col].str.replace("T", " ").str.replace("Z", ""))
    t = t[(t >= W0) & (t < W1)]
    rows.append((name, clock, len(t), t.min().strftime("%Y-%m-%d %H:%M:%S"), t.max().strftime("%Y-%m-%d %H:%M:%S")))
inventory = pd.DataFrame(rows, columns=["source", "clock", "rows", "first", "last"])
```

## Wrong: all badge readers

```python
import pandas as pd
W0, W1 = pd.Timestamp("2026-04-16 22:00"), pd.Timestamp("2026-04-17 06:00")
S_ = [("terminal_events", "data/terminal_events.csv", ",", "timestamp", "local"), ("badge_access_vct", "data/badge_access.csv", ",", "timestamp", "local"),
      ("anpr_reads", "data/anpr_reads.csv", ",", "timestamp", "local"), ("cell_dump", "data/cell_dump_vct.csv", ",", "timestamp", "local"),
      ("gps_tracker", "data/gps_tracker.csv", ",", "timestamp_utc", "UTC"), ("cdr_provider_b", "data/cdr_provider_b.csv", ";", "START_UTC", "UTC")]
rows = []
for name, path, sep, col, clock in S_:
    df = pd.read_csv(path, sep=sep, dtype=str)
    t = pd.to_datetime(df[col], utc=True).dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None) if clock == "UTC" else pd.to_datetime(df[col])
    t = t[(t >= W0) & (t < W1)]
    rows.append((name, clock, len(t), t.min().strftime("%Y-%m-%d %H:%M:%S"), t.max().strftime("%Y-%m-%d %H:%M:%S")))
inventory = pd.DataFrame(rows, columns=["source", "clock", "rows", "first", "last"])
```

## Hints

1. Write one small function that turns a column of times into local time, given the clock. Use it in a loop over `SOURCES`.
2. For UTC: `pd.to_datetime(..., utc=True).dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None)`.
3. Filter after converting: the window is in local time.

## Explanation

An inventory looks like administration, but it is the first analysis. It tells you which sources cover the night at all, how dense they are, and where their clocks differ. The cell dump starts at 00:30 because that is what was requested; the ANPR cameras record every passing car on the port roads, so their count is dominated by ordinary night traffic; the trackers are dense only while moving.

Write such an inventory down in your case notes, with the clock of every source. When a colleague later asks "did you look at X?", the answer is in the table, and so is the reason a source says nothing: no data, or no event.
