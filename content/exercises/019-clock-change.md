---
id: 19
title: The night the clock changed
type: build
lang: python
week: 4
phase: 2
data: [anpr_reads.csv]
skills: [tz_localize, elapsed time, daylight saving time]
minutes: 20
---
## Task

In the night of Saturday 28 to Sunday 29 March 2026 the clocks in the Netherlands went forward: at 02:00 local time it became 03:00.

The van `TV733A` was read by camera `CAM05` (Slikkenweg south) twice between midnight and 05:00 that night: once going north and once coming back. ANPR times are local clock readings.

Define:

- `naive_minutes`: the minutes between the two `CAM05` reads, computed by simply subtracting the clock readings;
- `real_minutes`: the minutes that really passed between the two reads.

Both as numbers (floats are fine).

## Starter

```python
import pandas as pd

reads = pd.read_csv("data/anpr_reads.csv", parse_dates=["timestamp"])
van = reads[(reads["plate_read"] == "TV733A") & (reads["camera_id"] == "CAM05")]
van = van[(van["timestamp"] >= "2026-03-29 00:00") & (van["timestamp"] < "2026-03-29 05:00")]
print(van)

naive_minutes = ...
real_minutes = ...
```

## Solution

```python
import pandas as pd

reads = pd.read_csv("data/anpr_reads.csv", parse_dates=["timestamp"])
van = reads[(reads["plate_read"] == "TV733A") & (reads["camera_id"] == "CAM05")]
van = van[(van["timestamp"] >= "2026-03-29 00:00") & (van["timestamp"] < "2026-03-29 05:00")].sort_values("timestamp")
print(van)

first, last = van["timestamp"].iloc[0], van["timestamp"].iloc[-1]
naive_minutes = (last - first).total_seconds() / 60

aware = van["timestamp"].dt.tz_localize("Europe/Amsterdam")
real_minutes = (aware.iloc[-1] - aware.iloc[0]).total_seconds() / 60
print(naive_minutes, real_minutes)
```

## Check

```python
c.value("naive_minutes", tol=0.01)
c.value("real_minutes", tol=0.01, msg="Attach the Dutch time zone to both readings before subtracting.")
```

## Wrong: naive twice

```python
import pandas as pd
reads = pd.read_csv("data/anpr_reads.csv", parse_dates=["timestamp"])
van = reads[(reads["plate_read"] == "TV733A") & (reads["camera_id"] == "CAM05") & (reads["timestamp"] >= "2026-03-29 00:00") & (reads["timestamp"] < "2026-03-29 05:00")]
naive_minutes = (van["timestamp"].max() - van["timestamp"].min()).total_seconds() / 60
real_minutes = naive_minutes
```

## Wrong: the clock change added instead of taken off

```python
import pandas as pd
reads = pd.read_csv("data/anpr_reads.csv", parse_dates=["timestamp"])
van = reads[(reads["plate_read"] == "TV733A") & (reads["camera_id"] == "CAM05") & (reads["timestamp"] >= "2026-03-29 00:00") & (reads["timestamp"] < "2026-03-29 05:00")]
naive_minutes = (van["timestamp"].max() - van["timestamp"].min()).total_seconds() / 60
real_minutes = naive_minutes + 60
```

## Hints

1. Subtracting two pandas timestamps gives a `Timedelta`; `.total_seconds() / 60` turns it into minutes.
2. Naive timestamps do not know about clock changes. Make them aware with `.dt.tz_localize("Europe/Amsterdam")`.
3. Subtracting two aware timestamps gives the real elapsed time.

## Explanation

The van stood still for 45 minutes, not 105. Between 01:53 and 03:38 on that clock, an hour simply did not exist. On the last Sunday of October the opposite happens: the hour from 02:00 to 03:00 occurs twice, and a naive subtraction gives an hour too little. (In October `tz_localize` will even refuse ambiguous times unless you tell it how to resolve them with `ambiguous=`.)

For durations, either work in UTC or use aware timestamps. Twice a year, naive local time is simply wrong, and a statement such as "the van was parked for almost two hours" would be false.
