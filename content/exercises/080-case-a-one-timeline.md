---
id: 80
title: "Case A, day 2: one timeline"
type: build
lang: python
week: 17
phase: 6
case: A
day: 2
data: [terminal_events.csv, badge_access.csv, cell_dump_vct.csv, anpr_reads.csv]
skills: [combining sources, a common schema, logged versus event time]
minutes: 40
---
## Task

Put everything relevant from the night (same window as day 1: 16 April 22:00 up to 17 April 06:00, local time) into **one table**, `timeline`, with the columns `time`, `source`, `subject` and `detail`:

| source | rows | `subject` | `detail` |
| --- | --- | --- | --- |
| `terminal` | terminal events of container `VQNU5715980`, or by straddle carrier `SC17` | the container | `event position (equipment)`, for example `stack move R07-01-05-1 (SC17)` |
| `badge` | badge `B711721` at any reader | the badge | the reader |
| `cell` | cell dump events of `+31605966051` and `+31605829129` | the number | `event_type cell cell_id`, for example `data cell 31003` |
| `anpr` | reads of cameras `CAM01` and `CAM02` | the plate as read | the camera |

`time` is a datetime; sort by `time`, then `source`, then `subject`.

Then define:

- `late`: the terminal events in the window (of `timeline`'s selection) that were **logged** more than 10 minutes after they happened: columns `event_id`, `time`, `logged_at` (datetimes) and `delay_min` (rounded to 1 decimal), sorted by `time`.
- `badge_to_move_min`: the minutes between the badge's **first** read in the window and the **first** `stack move` of the container after it, rounded to 1 decimal.

## Starter

```python
import pandas as pd

W0 = pd.Timestamp("2026-04-16 22:00")
W1 = pd.Timestamp("2026-04-17 06:00")

ev = pd.read_csv("data/terminal_events.csv", dtype=str)
badge = pd.read_csv("data/badge_access.csv", dtype=str)
dump = pd.read_csv("data/cell_dump_vct.csv", dtype=str)
anpr = pd.read_csv("data/anpr_reads.csv", dtype=str)

timeline = ...
late = ...
badge_to_move_min = ...
```

## Solution

```python
import pandas as pd

W0 = pd.Timestamp("2026-04-16 22:00")
W1 = pd.Timestamp("2026-04-17 06:00")
BOX = "VQNU5715980"

ev = pd.read_csv("data/terminal_events.csv", dtype=str)
badge = pd.read_csv("data/badge_access.csv", dtype=str)
dump = pd.read_csv("data/cell_dump_vct.csv", dtype=str)
anpr = pd.read_csv("data/anpr_reads.csv", dtype=str)


def in_window(df, col):
    t = pd.to_datetime(df[col])
    return df.assign(time=t)[(t >= W0) & (t < W1)]


t_ev = in_window(ev[(ev["container"] == BOX) | (ev["equipment"] == "SC17")], "timestamp")
t_badge = in_window(badge[badge["badge_id"] == "B711721"], "timestamp")
t_cell = in_window(dump[dump["msisdn"].isin(["+31605966051", "+31605829129"])], "timestamp")
t_anpr = in_window(anpr[anpr["camera_id"].isin(["CAM01", "CAM02"])], "timestamp")

parts = [
    pd.DataFrame({"time": t_ev["time"], "source": "terminal", "subject": t_ev["container"],
                  "detail": t_ev["event"] + " " + t_ev["position"] + " (" + t_ev["equipment"].fillna("") + ")"}),
    pd.DataFrame({"time": t_badge["time"], "source": "badge", "subject": t_badge["badge_id"], "detail": t_badge["reader"]}),
    pd.DataFrame({"time": t_cell["time"], "source": "cell", "subject": t_cell["msisdn"],
                  "detail": t_cell["event_type"] + " cell " + t_cell["cell_id"]}),
    pd.DataFrame({"time": t_anpr["time"], "source": "anpr", "subject": t_anpr["plate_read"], "detail": t_anpr["camera_id"]}),
]
timeline = pd.concat(parts, ignore_index=True).sort_values(["time", "source", "subject"]).reset_index(drop=True)

late = t_ev.assign(logged_at=pd.to_datetime(t_ev["logged_at"]))
late["delay_min"] = ((late["logged_at"] - late["time"]).dt.total_seconds() / 60).round(1)
late = late[late["delay_min"] > 10][["event_id", "time", "logged_at", "delay_min"]].sort_values("time").reset_index(drop=True)

first_badge = t_badge["time"].min()
moves = t_ev[(t_ev["container"] == BOX) & (t_ev["event"] == "stack move") & (t_ev["time"] > first_badge)]
badge_to_move_min = round((moves["time"].min() - first_badge).total_seconds() / 60, 1)
print(timeline.to_string())
print(late)
print(badge_to_move_min)
```

## Check

```python
c.frame("timeline", order=True, rows_msg="Four sources, each with its own filter, all within the window.")
c.frame("late", order=True, tol=0.05)
c.value("badge_to_move_min", tol=0.05)
```

## Wrong: terminal events placed at logging time

```python
import pandas as pd
W0, W1 = pd.Timestamp("2026-04-16 22:00"), pd.Timestamp("2026-04-17 06:00")
ev = pd.read_csv("data/terminal_events.csv", dtype=str)
badge = pd.read_csv("data/badge_access.csv", dtype=str)
dump = pd.read_csv("data/cell_dump_vct.csv", dtype=str)
anpr = pd.read_csv("data/anpr_reads.csv", dtype=str)
def win(df, col):
    t = pd.to_datetime(df[col])
    return df.assign(time=t)[(t >= W0) & (t < W1)]
te = win(ev[(ev["container"] == "VQNU5715980") | (ev["equipment"] == "SC17")], "logged_at")
tb = win(badge[badge["badge_id"] == "B711721"], "timestamp")
tc = win(dump[dump["msisdn"].isin(["+31605966051", "+31605829129"])], "timestamp")
ta = win(anpr[anpr["camera_id"].isin(["CAM01", "CAM02"])], "timestamp")
timeline = pd.concat([
    pd.DataFrame({"time": te["time"], "source": "terminal", "subject": te["container"], "detail": te["event"] + " " + te["position"] + " (" + te["equipment"].fillna("") + ")"}),
    pd.DataFrame({"time": tb["time"], "source": "badge", "subject": tb["badge_id"], "detail": tb["reader"]}),
    pd.DataFrame({"time": tc["time"], "source": "cell", "subject": tc["msisdn"], "detail": tc["event_type"] + " cell " + tc["cell_id"]}),
    pd.DataFrame({"time": ta["time"], "source": "anpr", "subject": ta["plate_read"], "detail": ta["camera_id"]}),
], ignore_index=True).sort_values(["time", "source", "subject"]).reset_index(drop=True)
late = pd.DataFrame(columns=["event_id", "time", "logged_at", "delay_min"])
badge_to_move_min = round((te.loc[te["event"] == "stack move", "time"].min() - tb["time"].min()).total_seconds() / 60, 1)
```

## Wrong: sorted by event id

```python
import pandas as pd
W0, W1 = pd.Timestamp("2026-04-16 22:00"), pd.Timestamp("2026-04-17 06:00")
ev = pd.read_csv("data/terminal_events.csv", dtype=str)
badge = pd.read_csv("data/badge_access.csv", dtype=str)
t = pd.to_datetime(ev["timestamp"])
te = ev.assign(time=t)[(t >= W0) & (t < W1) & ((ev["container"] == "VQNU5715980") | (ev["equipment"] == "SC17"))].sort_values("event_id")
tb = badge[badge["badge_id"] == "B711721"].assign(time=lambda d: pd.to_datetime(d["timestamp"]))
tb = tb[(tb["time"] >= W0) & (tb["time"] < W1)]
timeline = pd.DataFrame({"time": te["time"], "source": "terminal", "subject": te["container"], "detail": te["event"]}).reset_index(drop=True)
late = te.assign(logged_at=pd.to_datetime(te["logged_at"]))
late["delay_min"] = ((late["logged_at"] - late["time"]).dt.total_seconds() / 60).round(1)
late = late[late["delay_min"] > 10][["event_id", "time", "logged_at", "delay_min"]].reset_index(drop=True)
mv = te[(te["container"] == "VQNU5715980") & (te["event"] == "stack move") & (te["time"] > tb["time"].min())]
badge_to_move_min = round((mv["time"].iloc[0] - tb["time"].min()).total_seconds() / 60, 1)
```

## Hints

1. Give every source the same four columns before you combine them; `pd.concat` then stacks them.
2. Filter each source on its own condition first, then on the window. A small function `in_window(df, column)` saves repetition.
3. Terminal events have two times: when it happened (`timestamp`) and when the system recorded it (`logged_at`). The timeline uses the first.

## Explanation

Read the timeline from top to bottom. The prepaid phone appears at the fence at 01:33; the driver's badge opens the reefer gate at 01:32; ten minutes later SC17, operated with the driver's badge, moves the container to row 01, the row along the fence, without a work order. An hour later it is moved back, the badge opens the reefer gate again, and the driver's own phone shows up on the masts along the fence in between. Two cars passed the viaduct camera at 01:24, one read as `80FAGB`.

Two details deserve a note in your file. The two moves were logged 15 and 84 minutes after they happened, and in the wrong order: the system recorded the move back before the move out. Sorting by event id or logging time would have told a different story. And SC17 was also used by other drivers that evening, with their own badges and work orders: the machine is not the person.
