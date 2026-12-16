---
title: Dates, times and time zones
topic: time
---
**Know each source's clock.** Write it down in your inventory: local time, UTC, or a device clock that may be wrong.

```python
# text in UTC -> naive Dutch local time
t = pd.to_datetime(s, utc=True).dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None)

# naive local -> UTC (for comparing with a UTC source)
t = s.dt.tz_localize("Europe/Amsterdam", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("UTC")

# epoch milliseconds
t = pd.to_datetime(ms, unit="ms", utc=True)
```

**Daylight saving time.** The Netherlands is UTC+1 in winter and UTC+2 in summer. The clocks go forward on the last Sunday of March (02:00 becomes 03:00, so 02:30 does not exist) and back on the last Sunday of October (02:00–03:00 happens twice). Never correct a UTC source by adding a fixed number of hours; convert the zone.

**Day first.** Dutch dates are day first. Give the format explicitly. `errors="coerce"` hides the problem by turning failures into `NaT`; count them.

**Intervals.** Use half-open windows: `start <= t < end`. `between(a, b)` includes both ends.

**Late logging.** Systems often store when an event happened and when it was recorded. A timeline uses the first; the difference can itself be a finding.

Documentation: [time zone handling](https://pandas.pydata.org/docs/user_guide/timeseries.html#time-zone-handling).
