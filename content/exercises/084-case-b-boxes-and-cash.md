---
id: 84
title: "Case B, day 2: boxes and cash"
type: build
lang: python
week: 17
phase: 6
case: B
day: 2
data: [manifests.csv, terminal_events.csv, bank_a_transactions.csv]
skills: [event timing, merge_asof, base rates]
minutes: 40
---
## Task

The company deposits cash just under €10,000, again and again ("Just under the line"). Do the deposits follow the arrivals of its containers? And would they look as if they did, even if they did not?

1. Take all containers whose consignee starts with `kreekhof fresh` (ignoring case) and their `discharge` date (the date part of the `timestamp` of the `discharge` event). Define `flagged`: the sorted list of discharge dates (text `yyyy-mm-dd`) of containers that had at least one `stack move` **without a work order**.
2. Define `deposits`: the cash deposits into `NL46VELD8539911010`, with columns `timestamp` (datetime), `amount_eur`, `days_after_flagged` (whole days from the latest flagged date **on or before** the deposit date to the deposit date) and `days_after_any` (the same for the latest discharge date of **any** of the company's containers), sorted by `timestamp`.
3. Define `share_deposits`: the share of deposits made 0 to 10 days after a flagged date, rounded to 3 decimals.
4. The base rate: in the period from `2026-02-12` up to and including `2026-06-05`, what share of all **days** is 0 to 10 days after a flagged date (`share_days`), and what share is 0 to 10 days after **any** discharge date (`share_days_any`)? Both rounded to 3 decimals.

## Starter

```python
import numpy as np
import pandas as pd

man = pd.read_csv("data/manifests.csv", dtype=str)
ev = pd.read_csv("data/terminal_events.csv", dtype=str)
tx = pd.read_csv("data/bank_a_transactions.csv")

flagged = ...
deposits = ...
share_deposits = ...
share_days = ...
share_days_any = ...
```

## Solution

```python
import numpy as np
import pandas as pd

man = pd.read_csv("data/manifests.csv", dtype=str)
ev = pd.read_csv("data/terminal_events.csv", dtype=str)
tx = pd.read_csv("data/bank_a_transactions.csv")

boxes = man.loc[man["consignee"].str.lower().str.startswith("kreekhof fresh"), "container"]
e = ev[ev["container"].isin(boxes)]
arrivals = e[e["event"] == "discharge"].assign(day=lambda d: pd.to_datetime(d["timestamp"].str[:10]))
no_order = e.loc[(e["event"] == "stack move") & e["work_order"].isna(), "container"].unique()

flag_days = pd.DatetimeIndex(sorted(arrivals.loc[arrivals["container"].isin(no_order), "day"].unique()))
any_days = pd.DatetimeIndex(sorted(arrivals["day"].unique()))
flagged = [d.strftime("%Y-%m-%d") for d in flag_days]


def days_after(days, refs):
    """Whole days from the latest ref on or before each day (NaN if there is none)."""
    days = pd.DatetimeIndex(days)
    i = np.searchsorted(refs.values, days.values, side="right") - 1
    out = np.asarray((days - refs[np.maximum(i, 0)]).days, dtype=float)
    out[i < 0] = np.nan
    return out


cash = tx[(tx["to_iban"] == "NL46VELD8539911010") & (tx["channel"] == "cash deposit")].copy()
cash["timestamp"] = pd.to_datetime(cash["timestamp"])
day = cash["timestamp"].dt.normalize()
cash["days_after_flagged"] = days_after(day, flag_days)
cash["days_after_any"] = days_after(day, any_days)
deposits = cash[["timestamp", "amount_eur", "days_after_flagged", "days_after_any"]].sort_values("timestamp").reset_index(drop=True)

share_deposits = round(deposits["days_after_flagged"].between(0, 10).mean(), 3)

period = pd.date_range("2026-02-12", "2026-06-05", freq="D")
share_days = round(pd.Series(days_after(period, flag_days)).between(0, 10).mean(), 3)
share_days_any = round(pd.Series(days_after(period, any_days)).between(0, 10).mean(), 3)
print(flagged)
print(deposits.to_string())
print(share_deposits, share_days, share_days_any)
```

## Check

```python
c.collection("flagged")
c.frame("deposits", order=True)
c.value("share_deposits", tol=1e-3)
c.value("share_days", tol=1e-3, msg="Count every day of the period, not only the days with a deposit.")
c.value("share_days_any", tol=1e-3)
```

## Wrong: nearest arrival in either direction

```python
import numpy as np
import pandas as pd
man = pd.read_csv("data/manifests.csv", dtype=str)
ev = pd.read_csv("data/terminal_events.csv", dtype=str)
tx = pd.read_csv("data/bank_a_transactions.csv")
boxes = man.loc[man["consignee"].str.lower().str.startswith("kreekhof fresh"), "container"]
e = ev[ev["container"].isin(boxes)]
arr = e[e["event"] == "discharge"].assign(day=lambda d: pd.to_datetime(d["timestamp"].str[:10]))
no = e.loc[(e["event"] == "stack move") & e["work_order"].isna(), "container"].unique()
fd = pd.DataFrame({"ref": sorted(arr.loc[arr["container"].isin(no), "day"].unique())})
ad = pd.DataFrame({"ref": sorted(arr["day"].unique())})
flagged = [d.strftime("%Y-%m-%d") for d in fd["ref"]]
cash = tx[(tx["to_iban"] == "NL46VELD8539911010") & (tx["channel"] == "cash deposit")].copy()
cash["timestamp"] = pd.to_datetime(cash["timestamp"])
cash["day"] = cash["timestamp"].dt.normalize()
cash = cash.sort_values("day")
f = pd.merge_asof(cash, fd, left_on="day", right_on="ref", direction="nearest")
cash["days_after_flagged"] = (f["day"] - f["ref"]).dt.days.abs().astype(float).to_numpy()
a = pd.merge_asof(cash, ad, left_on="day", right_on="ref", direction="nearest")
cash["days_after_any"] = (a["day"] - a["ref"]).dt.days.abs().astype(float).to_numpy()
deposits = cash[["timestamp", "amount_eur", "days_after_flagged", "days_after_any"]].sort_values("timestamp").reset_index(drop=True)
share_deposits = round(deposits["days_after_flagged"].between(0, 10).mean(), 3)
p = pd.DataFrame({"day": pd.date_range("2026-02-12", "2026-06-05")})
share_days = round(((pd.merge_asof(p, fd, left_on="day", right_on="ref", direction="nearest")["day"] - pd.merge_asof(p, fd, left_on="day", right_on="ref", direction="nearest")["ref"]).dt.days.abs() <= 10).mean(), 3)
share_days_any = round(((pd.merge_asof(p, ad, left_on="day", right_on="ref", direction="nearest")["day"] - pd.merge_asof(p, ad, left_on="day", right_on="ref", direction="nearest")["ref"]).dt.days.abs() <= 10).mean(), 3)
```

## Wrong: base rate from the deposit days

```python
import numpy as np
import pandas as pd
man = pd.read_csv("data/manifests.csv", dtype=str)
ev = pd.read_csv("data/terminal_events.csv", dtype=str)
tx = pd.read_csv("data/bank_a_transactions.csv")
boxes = man.loc[man["consignee"].str.lower().str.startswith("kreekhof fresh"), "container"]
e = ev[ev["container"].isin(boxes)]
arr = e[e["event"] == "discharge"].assign(day=lambda d: pd.to_datetime(d["timestamp"].str[:10]))
no = e.loc[(e["event"] == "stack move") & e["work_order"].isna(), "container"].unique()
fdays = pd.DatetimeIndex(sorted(arr.loc[arr["container"].isin(no), "day"].unique()))
adays = pd.DatetimeIndex(sorted(arr["day"].unique()))
flagged = [d.strftime("%Y-%m-%d") for d in fdays]
def da(days, refs):
    days = pd.DatetimeIndex(days)
    i = np.searchsorted(refs.values, days.values, side="right") - 1
    o = np.asarray((days - refs[np.maximum(i, 0)]).days, dtype=float)
    o[i < 0] = np.nan
    return o
cash = tx[(tx["to_iban"] == "NL46VELD8539911010") & (tx["channel"] == "cash deposit")].copy()
cash["timestamp"] = pd.to_datetime(cash["timestamp"])
d = cash["timestamp"].dt.normalize()
cash["days_after_flagged"] = da(d, fdays)
cash["days_after_any"] = da(d, adays)
deposits = cash[["timestamp", "amount_eur", "days_after_flagged", "days_after_any"]].sort_values("timestamp").reset_index(drop=True)
share_deposits = round(deposits["days_after_flagged"].between(0, 10).mean(), 3)
share_days = share_deposits
share_days_any = round(deposits["days_after_any"].between(0, 10).mean(), 3)
```

## Hints

1. Flagged containers: the ones with a `stack move` whose `work_order` is empty. Their discharge dates are the reference dates.
2. "The latest reference date on or before": `np.searchsorted(refs, days, side="right") - 1` gives its position. `pd.merge_asof(..., direction="backward")` does the same with tables.
3. For the base rate, make a list of **all** days in the period with `pd.date_range`, and apply the same calculation to them.

## Explanation

Every deposit comes three to nine days after a flagged arrival. On its own that sounds conclusive, but the base rate says how surprising it is: about half of all days in the period are within ten days after such an arrival, so a random deposit would land in that window about half the time. All 23 doing so would be very unlikely by chance. Be careful with the arithmetic, though: deposits come in bursts of a few days, so they are not 23 independent draws. Count the bursts instead: six, each just after a flagged night. With a base rate of about 0.56, six out of six by chance is roughly 0.56⁶, about 3 percent. Still unlikely, but a far more modest claim than one in a million, and the honest one.

The comparison with *any* arrival shows the opposite. The company receives containers so often that almost every day is within ten days after some arrival. "The deposits follow arrivals" would be true for any company with frequent arrivals, and it proves nothing. The flagged nights make the difference, not the arrivals.

Whenever you say "X happens after Y", compute how often anything happens after Y.
