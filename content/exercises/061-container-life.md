---
id: 61
title: A container's life
type: build
lang: python
week: 12
phase: 4
data: [terminal_events.csv, manifests.csv]
skills: [timelines per entity, logged_at vs timestamp, aggregation with conditions]
minutes: 35
---
## Task

The terminal records every event in a container's life: discharge from the ship, stacking, moves within the yard, plugging in a reefer, departure. Each event has the moment it happened (`timestamp`) and the moment it was entered in the system (`logged_at`). Moves are normally made on a work order (`work_order`).

For the reefer containers (`45R1`) of vessel call `C26007`, define `life`: one row per container with the columns:

- `container`;
- `discharged`, `departed`: the times of the discharge and of the departure (`gate-out` or `load`), text `yyyy-mm-dd HH:MM`;
- `dwell_hours`: from discharge to departure, rounded to 1 decimal;
- `n_moves`: the number of `stack move` events;
- `n_no_order`: the number of `stack move` events without a work order;
- `max_log_delay_min`: the largest delay between `timestamp` and `logged_at` over all events of the container, in minutes, rounded to 1 decimal;

sorted by `n_no_order` from high to low, then by `container`.

## Starter

```python
import pandas as pd

ev = pd.read_csv("data/terminal_events.csv", parse_dates=["timestamp", "logged_at"])
man = pd.read_csv("data/manifests.csv", dtype=str)

life = ...
```

## Solution

```python
import pandas as pd

ev = pd.read_csv("data/terminal_events.csv", parse_dates=["timestamp", "logged_at"])
man = pd.read_csv("data/manifests.csv", dtype=str)

boxes = man[(man["call_id"] == "C26007") & (man["container_type"] == "45R1")]["container"].unique()
e = ev[ev["container"].isin(boxes)].copy()

e["delay_min"] = (e["logged_at"] - e["timestamp"]).dt.total_seconds() / 60
e["is_move"] = e["event"] == "stack move"
e["no_order"] = e["is_move"] & e["work_order"].isna()

disc = e[e["event"] == "discharge"].groupby("container")["timestamp"].min()
dep = e[e["event"].isin(["gate-out", "load"])].groupby("container")["timestamp"].max()

agg = e.groupby("container").agg(n_moves=("is_move", "sum"), n_no_order=("no_order", "sum"),
                                 max_log_delay_min=("delay_min", "max"))
agg["discharged"] = disc
agg["departed"] = dep
agg["dwell_hours"] = ((agg["departed"] - agg["discharged"]).dt.total_seconds() / 3600).round(1)
agg["max_log_delay_min"] = agg["max_log_delay_min"].round(1)
agg["discharged"] = agg["discharged"].dt.strftime("%Y-%m-%d %H:%M")
agg["departed"] = agg["departed"].dt.strftime("%Y-%m-%d %H:%M")

life = (agg.reset_index()[["container", "discharged", "departed", "dwell_hours", "n_moves", "n_no_order", "max_log_delay_min"]]
           .sort_values(["n_no_order", "container"], ascending=[False, True])
           .reset_index(drop=True))
print(life.head(15))
```

## Check

```python
c.frame("life", tol=1e-3, order=True)
```

## Wrong: delay measured the wrong way round

```python
import pandas as pd
ev = pd.read_csv("data/terminal_events.csv", parse_dates=["timestamp", "logged_at"])
man = pd.read_csv("data/manifests.csv", dtype=str)
boxes = man[(man["call_id"] == "C26007") & (man["container_type"] == "45R1")]["container"].unique()
e = ev[ev["container"].isin(boxes)].copy()
e["delay_min"] = (e["timestamp"] - e["logged_at"]).dt.total_seconds() / 60
e["is_move"] = e["event"] == "stack move"
e["no_order"] = e["is_move"] & e["work_order"].isna()
disc = e[e["event"] == "discharge"].groupby("container")["timestamp"].min()
dep = e[e["event"].isin(["gate-out", "load"])].groupby("container")["timestamp"].max()
a = e.groupby("container").agg(n_moves=("is_move", "sum"), n_no_order=("no_order", "sum"), max_log_delay_min=("delay_min", "max"))
a["dwell_hours"] = ((dep - disc).dt.total_seconds() / 3600).round(1)
a["discharged"] = disc.dt.strftime("%Y-%m-%d %H:%M")
a["departed"] = dep.dt.strftime("%Y-%m-%d %H:%M")
a["max_log_delay_min"] = a["max_log_delay_min"].round(1)
life = a.reset_index()[["container", "discharged", "departed", "dwell_hours", "n_moves", "n_no_order", "max_log_delay_min"]].sort_values(["n_no_order", "container"], ascending=[False, True]).reset_index(drop=True)
```

## Wrong: work orders missing on any event

```python
import pandas as pd
ev = pd.read_csv("data/terminal_events.csv", parse_dates=["timestamp", "logged_at"])
man = pd.read_csv("data/manifests.csv", dtype=str)
boxes = man[(man["call_id"] == "C26007") & (man["container_type"] == "45R1")]["container"].unique()
e = ev[ev["container"].isin(boxes)].copy()
e["delay_min"] = (e["logged_at"] - e["timestamp"]).dt.total_seconds() / 60
e["is_move"] = e["event"] == "stack move"
e["no_order"] = e["work_order"].isna()
disc = e[e["event"] == "discharge"].groupby("container")["timestamp"].min()
dep = e[e["event"].isin(["gate-out", "load"])].groupby("container")["timestamp"].max()
a = e.groupby("container").agg(n_moves=("is_move", "sum"), n_no_order=("no_order", "sum"), max_log_delay_min=("delay_min", "max"))
a["dwell_hours"] = ((dep - disc).dt.total_seconds() / 3600).round(1)
a["discharged"] = disc.dt.strftime("%Y-%m-%d %H:%M")
a["departed"] = dep.dt.strftime("%Y-%m-%d %H:%M")
a["max_log_delay_min"] = a["max_log_delay_min"].round(1)
life = a.reset_index()[["container", "discharged", "departed", "dwell_hours", "n_moves", "n_no_order", "max_log_delay_min"]].sort_values(["n_no_order", "container"], ascending=[False, True]).reset_index(drop=True)
```

## Hints

1. Find the containers in the manifests first, then select their events.
2. Make True/False columns (`is_move`, `no_order`) and sum them per container. Reefer plug-in and plug-out never have a work order, so "no order" only means something for moves.
3. Get the discharge and departure times with separate `groupby`s on filtered events; assigning a Series to a column of the per-container table aligns on the container.

## Explanation

Each container now has a short biography. Most of them look alike: discharged, stacked, plugged in, perhaps moved once on an order, collected within a day or two. A few do not: they were moved twice in the middle of the night, without a work order, by the same machine, and those moves were entered in the system long after they happened.

Neither fact proves anything alone. Planners do make moves by hand, and late logging happens on busy nights. The combination, on these containers, on the night after an arrival day, by a driver who switched to that night shift the same afternoon, is what an analyst puts in front of the team. `logged_at` is easy to ignore; here it is the column that shows the moves were entered after the fact.
