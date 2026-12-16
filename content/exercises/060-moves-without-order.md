---
id: 60
title: Moves without an order
type: build
lang: python
week: 12
phase: 4
data: [forklift_telematics.csv, warehouse_tasks.csv]
skills: [matching events to tasks in time windows, anti-join, summarising anomalies]
minutes: 35
---
## Task

In warehouse W2, every pallet move should belong to a task in the warehouse system. The forklifts' own telematics record every `drop` independently. A drop without a task is a pallet moved off the books.

A drop **matches** a task if the task has the same `truck_id`, the task's `to_location` equals the drop's `zone`, and the task's `done_time` is within **2 minutes** of the drop's `timestamp`.

Define:

- `unmatched`: all drops that match no task, with the columns `truck_id`, `operator_badge`, `timestamp` (text, `yyyy-mm-dd HH:MM:SS`) and `zone`, sorted by `timestamp`;
- `summary`: per date of the drop (column `date`) and `operator_badge`: `n_drops`, `first` and `last` (times as `HH:MM`) and `zones` (the distinct zones, sorted, joined with a space), sorted by `date`.

## Starter

```python
import pandas as pd

tele = pd.read_csv("data/forklift_telematics.csv", parse_dates=["timestamp"])
tasks = pd.read_csv("data/warehouse_tasks.csv", parse_dates=["planned_time", "done_time"])

unmatched = ...
summary = ...
```

## Solution

```python
import pandas as pd

tele = pd.read_csv("data/forklift_telematics.csv", parse_dates=["timestamp"])
tasks = pd.read_csv("data/warehouse_tasks.csv", parse_dates=["planned_time", "done_time"])

drops = tele[tele["event"] == "drop"].copy()
drops["drop_id"] = range(len(drops))

cand = drops.merge(tasks[["task_id", "truck_id", "to_location", "done_time"]],
                   left_on=["truck_id", "zone"], right_on=["truck_id", "to_location"], how="inner")
cand = cand[(cand["done_time"] - cand["timestamp"]).abs() <= pd.Timedelta("2min")]

un = drops[~drops["drop_id"].isin(cand["drop_id"])].sort_values("timestamp")
unmatched = pd.DataFrame({
    "truck_id": un["truck_id"],
    "operator_badge": un["operator_badge"],
    "timestamp": un["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S"),
    "zone": un["zone"],
}).reset_index(drop=True)

un = un.assign(date=un["timestamp"].dt.strftime("%Y-%m-%d"))
summary = (un.groupby(["date", "operator_badge"])
             .agg(n_drops=("zone", "size"), first=("timestamp", "min"), last=("timestamp", "max"),
                  zones=("zone", lambda s: " ".join(sorted(set(s)))))
             .reset_index())
summary["first"] = summary["first"].dt.strftime("%H:%M")
summary["last"] = summary["last"].dt.strftime("%H:%M")
summary = summary.sort_values("date").reset_index(drop=True)
print(len(drops), len(unmatched))
print(summary)
```

## Check

```python
c.frame("unmatched", rows_msg="A drop is matched by the same truck, the same location and a done time within 2 minutes.")
c.frame("summary", order=True)
```

## Wrong: lifts counted as well

```python
import pandas as pd
tele = pd.read_csv("data/forklift_telematics.csv", parse_dates=["timestamp"])
tasks = pd.read_csv("data/warehouse_tasks.csv", parse_dates=["planned_time", "done_time"])
d = tele[tele["event"].isin(["drop", "lift"])].copy()
d["drop_id"] = range(len(d))
c_ = d.merge(tasks, left_on=["truck_id", "zone"], right_on=["truck_id", "to_location"])
c_ = c_[(c_["done_time"] - c_["timestamp"]).abs() <= pd.Timedelta("2min")]
u = d[~d["drop_id"].isin(c_["drop_id"])].sort_values("timestamp")
unmatched = pd.DataFrame({"truck_id": u["truck_id"], "operator_badge": u["operator_badge"], "timestamp": u["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S"), "zone": u["zone"]}).reset_index(drop=True)
u = u.assign(date=u["timestamp"].dt.strftime("%Y-%m-%d"))
summary = u.groupby(["date", "operator_badge"]).agg(n_drops=("zone", "size"), first=("timestamp", "min"), last=("timestamp", "max"), zones=("zone", lambda s: " ".join(sorted(set(s))))).reset_index()
summary["first"] = summary["first"].dt.strftime("%H:%M")
summary["last"] = summary["last"].dt.strftime("%H:%M")
```

## Wrong: matched on the planned time

```python
import pandas as pd
tele = pd.read_csv("data/forklift_telematics.csv", parse_dates=["timestamp"])
tasks = pd.read_csv("data/warehouse_tasks.csv", parse_dates=["planned_time", "done_time"])
d = tele[tele["event"] == "drop"].copy()
d["drop_id"] = range(len(d))
c_ = d.merge(tasks, left_on=["truck_id", "zone"], right_on=["truck_id", "to_location"])
c_ = c_[(c_["planned_time"] - c_["timestamp"]).abs() <= pd.Timedelta("2min")]
u = d[~d["drop_id"].isin(c_["drop_id"])].sort_values("timestamp")
unmatched = pd.DataFrame({"truck_id": u["truck_id"], "operator_badge": u["operator_badge"], "timestamp": u["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S"), "zone": u["zone"]}).reset_index(drop=True)
u = u.assign(date=u["timestamp"].dt.strftime("%Y-%m-%d"))
summary = u.groupby(["date", "operator_badge"]).agg(n_drops=("zone", "size"), first=("timestamp", "min"), last=("timestamp", "max"), zones=("zone", lambda s: " ".join(sorted(set(s))))).reset_index()
summary["first"] = summary["first"].dt.strftime("%H:%M")
summary["last"] = summary["last"].dt.strftime("%H:%M")
```

## Hints

1. Number the drops first, so you can tell afterwards which ones found a task.
2. Merge drops and tasks on truck and location; this gives candidate pairs. Keep the pairs whose times are within 2 minutes.
3. The unmatched drops are those whose number is not among the kept pairs: an anti-join with `isin`.

## Explanation

Out of more than 22,000 drops, a handful have no task, and they are not random: one operator, one truck, the same two rarely used locations, between half past one and two in the morning, on three nights. Each of those nights is the night after an arrival day.

Two systems that record the same activity independently, here the warehouse system and the forklift's own telematics, are among the strongest sources you can get: one is what people *said* happened, the other what the machine *did*. Differences between them are where to look.

The window of 2 minutes and the match on location are assumptions. Test them: with a window of 5 minutes, does the list change? A result that only holds for one exact setting is weaker than one that holds for all reasonable settings.
