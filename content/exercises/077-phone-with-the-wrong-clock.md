---
id: 77
title: Phone with the wrong clock
type: build
lang: python
week: 15
phase: 5
data: [messages/device_01_kwik.txt, messages/device_03_kwik.txt]
skills: [matching records across sources, merge_asof, clock offsets, time zones]
minutes: 35
---
## Task

Device 1's chat with *Emma haven* and device 3's chat with *Tomasz* are the **same conversation**, seen from both phones. But the times do not agree. Find out by how much, correct device 3, and see what one side has that the other has not.

The setup reads both exports with `read_kwik` (from the previous exercises) into `d1` and `d3`.

1. Take device 1's chat `Emma haven` and device 3's chat `Tomasz`. For every message in device 3's chat, find the message **with the same text** in device 1's chat that is **nearest in time**, at most 3 hours away. Define `pairs`: the matched messages, columns `text`, `t1`, `t3` and `diff_min` (`t3 - t1` in minutes, rounded to 1 decimal), sorted by `t3`.
2. Define `offset_min`: the **median** of `diff_min`, rounded to a whole number of minutes (an `int`).
3. The offset fits one explanation: device 3 keeps its clock in UTC. Define `d3_local`: all of device 3's messages, with an extra column `time_local` holding Dutch local time (convert as a time zone, not by adding a fixed number), sorted as in `d3`.
4. Define `only_on_d3`: the messages in device 3's chat with no match on device 1, columns `time_local` and `text`, sorted by `time_local`.

## Setup

```python
from casebook import read_kwik

d1 = read_kwik("data/messages/device_01_kwik.txt")
d3 = read_kwik("data/messages/device_03_kwik.txt")
```

## Starter

```python
import pandas as pd

print(d1[d1["chat"] == "Emma haven"].head())
print(d3[d3["chat"] == "Tomasz"].head())

pairs = ...
offset_min = ...
d3_local = ...
only_on_d3 = ...
```

## Solution

```python
import pandas as pd

a = d1[d1["chat"] == "Emma haven"][["time", "text"]].rename(columns={"time": "t1"}).sort_values("t1")
b = d3[d3["chat"] == "Tomasz"][["time", "text"]].rename(columns={"time": "t3"}).sort_values("t3")

m = pd.merge_asof(b, a, left_on="t3", right_on="t1", by="text",
                  direction="nearest", tolerance=pd.Timedelta("3h"))
pairs = m.dropna(subset=["t1"]).copy()
pairs["diff_min"] = ((pairs["t3"] - pairs["t1"]).dt.total_seconds() / 60).round(1)
pairs = pairs[["text", "t1", "t3", "diff_min"]].sort_values("t3").reset_index(drop=True)

offset_min = int(round(pairs["diff_min"].median()))

d3_local = d3.copy()
d3_local["time_local"] = (d3_local["time"].dt.tz_localize("UTC")
                          .dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None))

unmatched = m[m["t1"].isna()]
only_on_d3 = (d3_local.loc[(d3_local["chat"] == "Tomasz") & d3_local["time"].isin(unmatched["t3"]), ["time_local", "text"]]
                .sort_values("time_local").reset_index(drop=True))
print(pairs)
print(offset_min)
print(only_on_d3)
```

## Check

```python
c.frame("pairs", order=True, tol=0.05, rows_msg="Match on the same text and the nearest time, at most 3 hours apart.")
c.value("offset_min")
c.frame("d3_local", order=True)
c.frame("only_on_d3", order=True)
```

## Wrong: matched on text alone

```python
import pandas as pd
a = d1[d1["chat"] == "Emma haven"][["time", "text"]].rename(columns={"time": "t1"})
b = d3[d3["chat"] == "Tomasz"][["time", "text"]].rename(columns={"time": "t3"})
m = b.merge(a, on="text", how="left")
pairs = m.dropna(subset=["t1"]).copy()
pairs["diff_min"] = ((pairs["t3"] - pairs["t1"]).dt.total_seconds() / 60).round(1)
pairs = pairs[["text", "t1", "t3", "diff_min"]].sort_values("t3").reset_index(drop=True)
offset_min = int(round(pairs["diff_min"].median()))
d3_local = d3.copy()
d3_local["time_local"] = d3_local["time"].dt.tz_localize("UTC").dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None)
only_on_d3 = d3_local.loc[(d3_local["chat"] == "Tomasz") & d3_local["time"].isin(m.loc[m["t1"].isna(), "t3"]), ["time_local", "text"]].sort_values("time_local").reset_index(drop=True)
```

## Wrong: correction in the wrong direction

```python
import pandas as pd
a = d1[d1["chat"] == "Emma haven"][["time", "text"]].rename(columns={"time": "t1"}).sort_values("t1")
b = d3[d3["chat"] == "Tomasz"][["time", "text"]].rename(columns={"time": "t3"}).sort_values("t3")
m = pd.merge_asof(b, a, left_on="t3", right_on="t1", by="text", direction="nearest", tolerance=pd.Timedelta("3h"))
pairs = m.dropna(subset=["t1"]).copy()
pairs["diff_min"] = ((pairs["t3"] - pairs["t1"]).dt.total_seconds() / 60).round(1)
pairs = pairs[["text", "t1", "t3", "diff_min"]].sort_values("t3").reset_index(drop=True)
offset_min = int(round(pairs["diff_min"].median()))
d3_local = d3.copy()
d3_local["time_local"] = d3_local["time"] + pd.Timedelta(minutes=offset_min)
only_on_d3 = d3_local.loc[(d3_local["chat"] == "Tomasz") & d3_local["time"].isin(m.loc[m["t1"].isna(), "t3"]), ["time_local", "text"]].sort_values("time_local").reset_index(drop=True)
```

## Hints

1. `pd.merge_asof(left, right, left_on=..., right_on=..., by="text", direction="nearest", tolerance=pd.Timedelta("3h"))`. Both sides must be sorted by their time column.
2. The same text occurs several times (once per night); that is why you need the nearest one, not every one.
3. `tz_localize("UTC")` says "these times are UTC"; `tz_convert("Europe/Amsterdam")` translates them.
4. Messages without a match have an empty `t1` after the `merge_asof`.

## Explanation

The differences are all close to two hours, with a scatter of up to a minute: each phone stamps a message when it sends or receives it, so the two copies are never exactly the same. Two hours is exactly the difference between UTC and Dutch summer time. Messages before 29 March would have been off by one hour, so a fixed correction of "two hours" would have been wrong for them; converting the time zone is right for both.

The messages that occur only on device 3 are the interesting part. Three times "ff wissen dit allemaal" (delete all this), which on device 1 appears as a deleted message, and the announcement of a new number, which device 1 never received in this chat because device 1 *is* the new number. Comparing two copies of one conversation tells you what was deleted, and when.

Never trust a device clock without checking it against something else: another copy of the conversation, network records, or a known event.
