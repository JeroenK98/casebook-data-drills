---
id: 57
title: Driving together
type: build
lang: python
week: 12
phase: 4
data: [anpr_reads.csv]
skills: [self-join in a time window, counting distinct cameras, convoy detection]
minutes: 35
---
## Task

Two vehicles that pass the same cameras within a minute of each other, camera after camera, are probably driving together. Find such pairs in the small hours, when there is little traffic and coincidences are rare.

Use only reads from **00:00 to 05:00** (hour 0 to 4), local clock. For each calendar date:

1. Pair every read with every read of **another** plate at the same camera on the same date, at most **60 seconds** apart.
2. Count, per date and pair of plates, the number of **different cameras** at which they were seen together. A pair drove together that night if that number is at least 3.

Define `together`: one row per date and pair (write each pair once, with `plate_a` alphabetically before `plate_b`), with the columns `date`, `plate_a`, `plate_b` and `n_cameras`, sorted by `date` and `plate_a`. Define `per_plate`: for every plate in `together`, the number of dates (`n_nights`) and its partners (`partners`, sorted, joined with a space), sorted by `n_nights` from high to low, then by `plate`.

## Starter

```python
import pandas as pd

reads = pd.read_csv("data/anpr_reads.csv", parse_dates=["timestamp"])

together = ...
per_plate = ...
```

## Solution

```python
import pandas as pd

reads = pd.read_csv("data/anpr_reads.csv", parse_dates=["timestamp"])
night = reads[reads["timestamp"].dt.hour < 5].copy()
night["date"] = night["timestamp"].dt.strftime("%Y-%m-%d")
x = night[["date", "camera_id", "plate_read", "timestamp"]]

pairs = x.merge(x, on=["date", "camera_id"], suffixes=("_a", "_b"))
pairs = pairs[(pairs["plate_read_a"] < pairs["plate_read_b"])
              & ((pairs["timestamp_a"] - pairs["timestamp_b"]).abs() <= pd.Timedelta("60s"))]

together = (pairs.groupby(["date", "plate_read_a", "plate_read_b"])["camera_id"].nunique()
                 .reset_index(name="n_cameras")
                 .rename(columns={"plate_read_a": "plate_a", "plate_read_b": "plate_b"}))
together = together[together["n_cameras"] >= 3].sort_values(["date", "plate_a"]).reset_index(drop=True)

both = pd.concat([
    together.rename(columns={"plate_a": "plate", "plate_b": "partner"}),
    together.rename(columns={"plate_b": "plate", "plate_a": "partner"}),
])
per_plate = (both.groupby("plate")
                 .agg(n_nights=("date", "nunique"), partners=("partner", lambda s: " ".join(sorted(set(s)))))
                 .reset_index()
                 .sort_values(["n_nights", "plate"], ascending=[False, True]))
print(together)
print(per_plate)
```

## Check

```python
c.frame("together", cols=["date", "plate_a", "plate_b", "n_cameras"])
c.frame("per_plate", order=True)
```

## Wrong: counting reads instead of cameras

```python
import pandas as pd
reads = pd.read_csv("data/anpr_reads.csv", parse_dates=["timestamp"])
n = reads[reads["timestamp"].dt.hour < 5].copy()
n["date"] = n["timestamp"].dt.strftime("%Y-%m-%d")
x = n[["date", "camera_id", "plate_read", "timestamp"]]
p = x.merge(x, on=["date", "camera_id"], suffixes=("_a", "_b"))
p = p[(p["plate_read_a"] < p["plate_read_b"]) & ((p["timestamp_a"] - p["timestamp_b"]).abs() <= pd.Timedelta("60s"))]
together = p.groupby(["date", "plate_read_a", "plate_read_b"]).size().reset_index(name="n_cameras").rename(columns={"plate_read_a": "plate_a", "plate_read_b": "plate_b"})
together = together[together["n_cameras"] >= 3].sort_values(["date", "plate_a"]).reset_index(drop=True)
b = pd.concat([together.rename(columns={"plate_a": "plate", "plate_b": "partner"}), together.rename(columns={"plate_b": "plate", "plate_a": "partner"})])
per_plate = b.groupby("plate").agg(n_nights=("date", "nunique"), partners=("partner", lambda s: " ".join(sorted(set(s))))).reset_index().sort_values(["n_nights", "plate"], ascending=[False, True])
```

## Wrong: the whole night including the shift change

```python
import pandas as pd
reads = pd.read_csv("data/anpr_reads.csv", parse_dates=["timestamp"])
n = reads[(reads["timestamp"].dt.hour < 6) | (reads["timestamp"].dt.hour >= 22)].copy()
n["date"] = (n["timestamp"] - pd.Timedelta(hours=12)).dt.strftime("%Y-%m-%d")
x = n[["date", "camera_id", "plate_read", "timestamp"]]
p = x.merge(x, on=["date", "camera_id"], suffixes=("_a", "_b"))
p = p[(p["plate_read_a"] < p["plate_read_b"]) & ((p["timestamp_a"] - p["timestamp_b"]).abs() <= pd.Timedelta("60s"))]
together = p.groupby(["date", "plate_read_a", "plate_read_b"])["camera_id"].nunique().reset_index(name="n_cameras").rename(columns={"plate_read_a": "plate_a", "plate_read_b": "plate_b"})
together = together[together["n_cameras"] >= 3].sort_values(["date", "plate_a"]).reset_index(drop=True)
b = pd.concat([together.rename(columns={"plate_a": "plate", "plate_b": "partner"}), together.rename(columns={"plate_b": "plate", "plate_a": "partner"})])
per_plate = b.groupby("plate").agg(n_nights=("date", "nunique"), partners=("partner", lambda s: " ".join(sorted(set(s))))).reset_index().sort_values(["n_nights", "plate"], ascending=[False, True])
```

## Hints

1. A self-join: merge the night reads with themselves on date and camera. Then filter on the time difference and on `plate_read_a < plate_read_b`, which removes pairs of a plate with itself and keeps every pair once.
2. `groupby([...])["camera_id"].nunique()` counts different cameras.
3. For `per_plate`, every pair counts for both plates: stack the table with the columns swapped.

## Explanation

The second wrong answer shows why the window matters. Around 22:00 and 06:00, shifts change at the terminal, and colleagues drive the same road at the same time every day. Those pairs are real, innocent and numerous, and they would bury the pattern you are looking for. Choosing a window where coincidences are rare is part of the method; so is saying in the report that you did.

Counting reads instead of cameras is the subtler mistake: a camera with two lanes may read the same vehicle twice, and two vehicles waiting at a red light next to one camera can produce several reads without ever driving together.

One plate stands out: it drove together with four different vans on four nights. Vans change, the car stays. Note the dates. Two of them are the nights before an arrival day you saw in the roster exercises, and one is the night of the clock change.
