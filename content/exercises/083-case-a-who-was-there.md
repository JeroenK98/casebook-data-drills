---
id: 83
title: "Case A, day 3: who was there?"
type: build
lang: python
week: 17
phase: 6
case: A
day: 3
data: [anpr_reads.csv, vehicle_register.csv, cell_dump_vct.csv, subscriptions.csv]
skills: [comparing two events, fuzzy plate matching, validity dates]
minutes: 40
---
## Task

One night is a coincidence; two nights are a pattern. There is a second cell dump, of the night of **26 to 27 March**, a night on which another reefer container of the same importer stood at the terminal. Both dumps cover 00:30 to 04:30.

1. **Vehicles.** Take the ANPR reads of cameras `CAM01` and `CAM02` between 00:30 and 04:30 on **27 March** and on **17 April**. Define `plates` with columns `night` (`"03-27"` or `"04-17"`), `time` (datetime), `plate_read` and `plate`: the registered plate (with dashes, from `vehicle_register.csv`) whose characters without dashes are **equal** to the read, or, if there is none, the **only** registered plate of the same length that differs in **exactly one** position. Sorted by `time`.
2. Define `same_car`: the sorted list of registered plates seen on **both** nights, and `keeper`: the `keeper_type` and `keeper_id` of the first one as a tuple.
3. **Phones.** Define `both_numbers`: the sorted list of numbers in the cell dump on both nights (`VD-0326` and `VD-0416`).
4. Define `prepaids`: per dump, the numbers whose subscription **valid on the day of the event** is `prepaid`, with events between 01:00 and 03:00; columns `dump_request` and `msisdn`, sorted.

## Starter

```python
import pandas as pd

anpr = pd.read_csv("data/anpr_reads.csv", dtype=str)
veh = pd.read_csv("data/vehicle_register.csv", dtype=str)
dump = pd.read_csv("data/cell_dump_vct.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)

plates = ...
same_car = ...
keeper = ...
both_numbers = ...
prepaids = ...
```

## Solution

```python
import pandas as pd

anpr = pd.read_csv("data/anpr_reads.csv", dtype=str)
veh = pd.read_csv("data/vehicle_register.csv", dtype=str)
dump = pd.read_csv("data/cell_dump_vct.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)

# 1. vehicles
a = anpr[anpr["camera_id"].isin(["CAM01", "CAM02"])].copy()
a["time"] = pd.to_datetime(a["timestamp"])
parts = []
for night, day in (("03-27", "2026-03-27"), ("04-17", "2026-04-17")):
    w0, w1 = pd.Timestamp(day + " 00:30"), pd.Timestamp(day + " 04:30")
    parts.append(a[(a["time"] >= w0) & (a["time"] < w1)].assign(night=night))
reads = pd.concat(parts)

bare = dict(zip(veh["plate"].str.replace("-", "", regex=False), veh["plate"]))


def resolve(read):
    if read in bare:
        return bare[read]
    close = [p for p in bare if len(p) == len(read) and sum(x != y for x, y in zip(p, read)) == 1]
    return bare[close[0]] if len(close) == 1 else None


reads["plate"] = reads["plate_read"].map(resolve)
plates = reads[["night", "time", "plate_read", "plate"]].sort_values("time").reset_index(drop=True)

per_night = plates.dropna(subset=["plate"]).groupby("plate")["night"].nunique()
same_car = sorted(per_night[per_night == 2].index)
k = veh.set_index("plate").loc[same_car[0]]
keeper = (k["keeper_type"], k["keeper_id"])

# 3. phones on both nights
n = dump.groupby("msisdn")["dump_request"].nunique()
both_numbers = sorted(n[n == 2].index)

# 4. prepaids in the core hours, with the subscription valid that day
d = dump[(dump["timestamp"].str[11:16] >= "01:00") & (dump["timestamp"].str[11:16] < "03:00")].copy()
d["day"] = d["timestamp"].str[:10]
v = d[["dump_request", "msisdn", "day"]].drop_duplicates().merge(subs, on="msisdn", how="left")
valid = (v["start_date"] <= v["day"]) & (v["end_date"].isna() | (v["end_date"] >= v["day"]))
prepaids = (v[valid & (v["contract"] == "prepaid")][["dump_request", "msisdn"]]
              .drop_duplicates().sort_values(["dump_request", "msisdn"]).reset_index(drop=True))
print(plates)
print(same_car, keeper)
print(both_numbers)
print(prepaids)
```

## Check

```python
c.frame("plates", order=True)
c.collection("same_car")
c.value("keeper")
c.collection("both_numbers")
c.frame("prepaids", order=True)
```

## Wrong: exact reads only

```python
import pandas as pd
anpr = pd.read_csv("data/anpr_reads.csv", dtype=str)
veh = pd.read_csv("data/vehicle_register.csv", dtype=str)
dump = pd.read_csv("data/cell_dump_vct.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)
a = anpr[anpr["camera_id"].isin(["CAM01", "CAM02"])].copy()
a["time"] = pd.to_datetime(a["timestamp"])
r = pd.concat([a[(a["time"] >= pd.Timestamp(d + " 00:30")) & (a["time"] < pd.Timestamp(d + " 04:30"))].assign(night=n) for n, d in (("03-27", "2026-03-27"), ("04-17", "2026-04-17"))])
bare = dict(zip(veh["plate"].str.replace("-", "", regex=False), veh["plate"]))
r["plate"] = r["plate_read"].map(bare)
plates = r[["night", "time", "plate_read", "plate"]].sort_values("time").reset_index(drop=True)
pn = plates.dropna(subset=["plate"]).groupby("plate")["night"].nunique()
same_car = sorted(pn[pn == 2].index)
keeper = None
n = dump.groupby("msisdn")["dump_request"].nunique()
both_numbers = sorted(n[n == 2].index)
d = dump[(dump["timestamp"].str[11:16] >= "01:00") & (dump["timestamp"].str[11:16] < "03:00")].copy()
d["day"] = d["timestamp"].str[:10]
v = d[["dump_request", "msisdn", "day"]].drop_duplicates().merge(subs, on="msisdn", how="left")
ok = (v["start_date"] <= v["day"]) & (v["end_date"].isna() | (v["end_date"] >= v["day"]))
prepaids = v[ok & (v["contract"] == "prepaid")][["dump_request", "msisdn"]].drop_duplicates().sort_values(["dump_request", "msisdn"]).reset_index(drop=True)
```

## Wrong: rows counted instead of nights

```python
import pandas as pd
anpr = pd.read_csv("data/anpr_reads.csv", dtype=str)
veh = pd.read_csv("data/vehicle_register.csv", dtype=str)
dump = pd.read_csv("data/cell_dump_vct.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)
a = anpr[anpr["camera_id"].isin(["CAM01", "CAM02"])].copy()
a["time"] = pd.to_datetime(a["timestamp"])
r = pd.concat([a[(a["time"] >= pd.Timestamp(d + " 00:30")) & (a["time"] < pd.Timestamp(d + " 04:30"))].assign(night=n) for n, d in (("03-27", "2026-03-27"), ("04-17", "2026-04-17"))])
bare = dict(zip(veh["plate"].str.replace("-", "", regex=False), veh["plate"]))
def res(x):
    if x in bare:
        return bare[x]
    cl = [p for p in bare if len(p) == len(x) and sum(i != j for i, j in zip(p, x)) == 1]
    return bare[cl[0]] if len(cl) == 1 else None
r["plate"] = r["plate_read"].map(res)
plates = r[["night", "time", "plate_read", "plate"]].sort_values("time").reset_index(drop=True)
pn = plates["plate"].value_counts()
same_car = sorted(pn[pn >= 2].index)
k = veh.set_index("plate").loc[same_car[0]]
keeper = (k["keeper_type"], k["keeper_id"])
n = dump["msisdn"].value_counts()
both_numbers = sorted(n[n >= 2].index)
d = dump[(dump["timestamp"].str[11:16] >= "01:00") & (dump["timestamp"].str[11:16] < "03:00")].copy()
d["day"] = d["timestamp"].str[:10]
v = d[["dump_request", "msisdn", "day"]].drop_duplicates().merge(subs, on="msisdn", how="left")
ok = (v["start_date"] <= v["day"]) & (v["end_date"].isna() | (v["end_date"] >= v["day"]))
prepaids = v[ok & (v["contract"] == "prepaid")][["dump_request", "msisdn"]].drop_duplicates().sort_values(["dump_request", "msisdn"]).reset_index(drop=True)
```

## Hints

1. Build a dictionary from the plate without dashes to the plate with dashes. A read that is not in it gets a second chance: compare it with every registered plate of the same length and count the positions that differ.
2. "On both nights": group by plate (or number) and count the different nights.
3. For the prepaids: the subscription valid on the day of the event, as in "A colleague's script".

## Explanation

On both nights the same pattern: a black car, kept by the importer itself, followed half a minute later by a white rental van, past the viaduct towards the terminal at about 01:20. On the second night the camera misread the car's plate; without the one-character match, the car would have appeared on one night only.

The phones show a different picture. Only one number was at the fence on both nights: the straddle carrier driver's own phone, and the driver was on a (swapped) night shift both times, so that presence is explained by work as much as by anything else. On each night there was one active prepaid number, but not the same one. That is not a contradiction: from the subscriptions and the contact sets ("Same person, new number?") you know that these two prepaids are successive numbers of one user. A comparison of two nights by number alone would have missed the most important link.
