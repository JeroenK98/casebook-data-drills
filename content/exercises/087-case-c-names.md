---
id: 87
title: "Case C, day 2: names"
type: build
lang: python
week: 18
phase: 6
case: C
day: 2
data: [cell_sites.csv, subscriptions.csv, persons.csv, messages/device_contacts.csv]
skills: [attribution, independent sources, keeping identifiers as text]
minutes: 40
---
## Task

Prepaid numbers carry no name. Attribution needs routes that do not depend on each other. Use two.

**Route 1: the phone in the same pocket.** As in "Two phones, one pocket": for every number in `CHAIN`, find the other target (not in `CHAIN`) with the highest share of the prepaid's active days on which both had an event at the same antenna site within 15 minutes. Define `coloc` with columns `prepaid`, `number`, `share` (2 decimals), and the `person_id`, `first_name` and `last_name` of the holder of `number`'s subscription valid on the prepaid's first active day; in the order of `CHAIN`.

**Route 2: how others saved the number.** The forensic reports list the contacts stored on the seized phones in `messages/device_contacts.csv`. Define `saved_as`: the entries whose number is one of `CHAIN`, with columns `device`, `contact_name` and `number` (as `+31...`), sorted by `device`.

Then define `agree`: the sorted list of distinct `contact_name`s in `saved_as` that are equal to a `first_name` in `coloc`.

## Setup

```python
from casebook import load_calls

calls = load_calls()
CHAIN = ["+31609587624", "+31609211668", "+31605829129", "+31607844159"]
```

## Starter

```python
import pandas as pd

cells = pd.read_csv("data/cell_sites.csv")
subs = pd.read_csv("data/subscriptions.csv", dtype=str)
per = pd.read_csv("data/persons.csv", dtype=str)
contacts = pd.read_csv("data/messages/device_contacts.csv")

coloc = ...
saved_as = ...
agree = ...
```

## Solution

```python
import pandas as pd

cells = pd.read_csv("data/cell_sites.csv")
subs = pd.read_csv("data/subscriptions.csv", dtype=str)
per = pd.read_csv("data/persons.csv", dtype=str)
contacts = pd.read_csv("data/messages/device_contacts.csv", dtype=str)

ev = calls.merge(cells[["cell_id", "site_id"]], on="cell_id", how="left", validate="many_to_one")
ev["day"] = ev["start_local"].dt.strftime("%Y-%m-%d")
pre = ev[ev["target"].isin(CHAIN)][["target", "site_id", "start_local", "day"]]
oth = ev[~ev["target"].isin(CHAIN)][["target", "site_id", "start_local"]]
pairs = pre.merge(oth, on="site_id", suffixes=("", "_o"))
pairs = pairs[(pairs["start_local"] - pairs["start_local_o"]).abs() <= pd.Timedelta("15min")]
active = pre.groupby("target")["day"].nunique()
first_day = pre.groupby("target")["day"].min()
tog = pairs.groupby(["target", "target_o"])["day"].nunique().reset_index(name="days")
tog["share"] = (tog["days"] / tog["target"].map(active)).round(2)
best = (tog.sort_values(["target", "share", "target_o"], ascending=[True, False, True])
           .groupby("target").head(1)
           .rename(columns={"target": "prepaid", "target_o": "number"}))

v = best.merge(subs, left_on="number", right_on="msisdn", how="left")
d = v["prepaid"].map(first_day)
v = v[(v["start_date"] <= d) & (v["end_date"].isna() | (v["end_date"] >= d))]
coloc = (v.merge(per, left_on="owner_person_id", right_on="person_id", how="left")
          [["prepaid", "number", "share", "person_id", "first_name", "last_name"]]
          .set_index("prepaid").loc[CHAIN].reset_index())

contacts["number"] = "+" + contacts["number"].str.lstrip("+")
saved_as = (contacts[contacts["number"].isin(CHAIN)][["device", "contact_name", "number"]]
              .sort_values("device").reset_index(drop=True))

agree = sorted(set(saved_as["contact_name"]) & set(coloc["first_name"]))
print(coloc)
print(saved_as)
print(agree)
```

## Check

```python
c.frame("coloc", order=True, tol=1e-3)
c.frame("saved_as", order=True, rows_msg="Read the contact list with dtype=str; the numbers are stored without '+'.")
c.collection("agree")
```

## Wrong: contact numbers read as integers

```python
import pandas as pd
cells = pd.read_csv("data/cell_sites.csv")
subs = pd.read_csv("data/subscriptions.csv", dtype=str)
per = pd.read_csv("data/persons.csv", dtype=str)
contacts = pd.read_csv("data/messages/device_contacts.csv")
ev = calls.merge(cells[["cell_id", "site_id"]], on="cell_id", how="left")
ev["day"] = ev["start_local"].dt.strftime("%Y-%m-%d")
pre = ev[ev["target"].isin(CHAIN)][["target", "site_id", "start_local", "day"]]
oth = ev[~ev["target"].isin(CHAIN)][["target", "site_id", "start_local"]]
p = pre.merge(oth, on="site_id", suffixes=("", "_o"))
p = p[(p["start_local"] - p["start_local_o"]).abs() <= pd.Timedelta("15min")]
act = pre.groupby("target")["day"].nunique()
fd = pre.groupby("target")["day"].min()
t = p.groupby(["target", "target_o"])["day"].nunique().reset_index(name="days")
t["share"] = (t["days"] / t["target"].map(act)).round(2)
b = t.sort_values(["target", "share", "target_o"], ascending=[True, False, True]).groupby("target").head(1).rename(columns={"target": "prepaid", "target_o": "number"})
v = b.merge(subs, left_on="number", right_on="msisdn")
d = v["prepaid"].map(fd)
v = v[(v["start_date"] <= d) & (v["end_date"].isna() | (v["end_date"] >= d))]
coloc = v.merge(per, left_on="owner_person_id", right_on="person_id")[["prepaid", "number", "share", "person_id", "first_name", "last_name"]].set_index("prepaid").loc[CHAIN].reset_index()
saved_as = contacts[contacts["number"].astype(str).isin(CHAIN)][["device", "contact_name", "number"]].sort_values("device").reset_index(drop=True)
agree = sorted(set(saved_as["contact_name"]) & set(coloc["first_name"]))
```

## Wrong: events counted instead of days

```python
import pandas as pd
cells = pd.read_csv("data/cell_sites.csv")
subs = pd.read_csv("data/subscriptions.csv", dtype=str)
per = pd.read_csv("data/persons.csv", dtype=str)
contacts = pd.read_csv("data/messages/device_contacts.csv", dtype=str)
ev = calls.merge(cells[["cell_id", "site_id"]], on="cell_id", how="left")
ev["day"] = ev["start_local"].dt.strftime("%Y-%m-%d")
pre = ev[ev["target"].isin(CHAIN)][["target", "site_id", "start_local", "day"]]
oth = ev[~ev["target"].isin(CHAIN)][["target", "site_id", "start_local"]]
p = pre.merge(oth, on="site_id", suffixes=("", "_o"))
p = p[(p["start_local"] - p["start_local_o"]).abs() <= pd.Timedelta("15min")]
act = pre.groupby("target").size()
fd = pre.groupby("target")["day"].min()
t = p.groupby(["target", "target_o"]).size().reset_index(name="days")
t["share"] = (t["days"] / t["target"].map(act)).round(2)
b = t.sort_values(["target", "share", "target_o"], ascending=[True, False, True]).groupby("target").head(1).rename(columns={"target": "prepaid", "target_o": "number"})
v = b.merge(subs, left_on="number", right_on="msisdn")
d = v["prepaid"].map(fd)
v = v[(v["start_date"] <= d) & (v["end_date"].isna() | (v["end_date"] >= d))]
coloc = v.merge(per, left_on="owner_person_id", right_on="person_id")[["prepaid", "number", "share", "person_id", "first_name", "last_name"]].set_index("prepaid").loc[CHAIN].reset_index()
contacts["number"] = "+" + contacts["number"]
saved_as = contacts[contacts["number"].isin(CHAIN)][["device", "contact_name", "number"]].sort_values("device").reset_index(drop=True)
agree = sorted(set(saved_as["contact_name"]) & set(coloc["first_name"]))
```

## Hints

1. Route 1 is "Two phones, one pocket" again, keeping only the top partner per prepaid, followed by the subscription valid on that day and `persons.csv`.
2. Read `device_contacts.csv` with `dtype=str`. Without it, `31605829129` becomes an integer and the leading `+` can never be compared.
3. `agree` is a set intersection.

## Explanation

Route 1 points at one postpaid phone for all four prepaids, held by Tomasz Doornbos, the founding director of the importer. Route 2 is independent of it: on the driver's phone, the third prepaid number is saved as *Tomasz*. The two routes meet in one first name. Neither proves identity alone. A shared mast fits a colleague or a partner, and a contact name is what someone typed. Together, from independent sources, with the handset chain of day 1, they make a strong attribution.

Report attribution with its routes, not just its conclusion: "the user of these numbers is very likely T. Doornbos, because (1) ... (2) ... (3) ...". A reader can then weigh each route, and a defence lawyer will attack each one separately.
