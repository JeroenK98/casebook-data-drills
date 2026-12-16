---
id: 88
title: "Case C, day 1: one person, four numbers"
type: build
lang: python
week: 18
phase: 6
case: C
day: 1
data: [subscriptions.csv, handset_history.csv, cdr_provider_a.csv, cdr_provider_b.csv, cdr_provider_c.xlsx]
skills: [identifier chains, handsets, combining evidence]
minutes: 40
---
## Task

Read the briefing of Case C first. The setup loads `calls` (all providers, as in Phase V) and lists the four numbers in `CHAIN`, in the order in which they were used.

1. `chain`: one row per number, in the order of `CHAIN`, with `msisdn`, `start_date` and `end_date` of its subscription (text; an empty end date stays empty), `imeis` (the different IMEIs in `handset_history.csv` for the number's IMSI, sorted, joined with `", "`), `first_event` and `last_event` (the date of the first and last record in `calls`, text `yyyy-mm-dd`) and `n_contacts` (different other parties in voice and sms).
2. `handsets`: the IMEIs used by **more than one** of the four numbers, with columns `imei` and `numbers` (the numbers, in the order of `CHAIN`, joined with `", "`), sorted by `imei`.
3. `gaps`: a list of the number of days between the `end_date` of each number and the `start_date` of the next (three values).
4. `jaccard`: a list of the Jaccard similarities of the contact sets (voice and sms) of each number and the next (three values, rounded to 3 decimals).

## Setup

```python
from casebook import load_calls

calls = load_calls()
CHAIN = ["+31609587624", "+31609211668", "+31605829129", "+31607844159"]
```

## Starter

```python
import pandas as pd

subs = pd.read_csv("data/subscriptions.csv", dtype=str)
hand = pd.read_csv("data/handset_history.csv", dtype=str)

chain = ...
handsets = ...
gaps = ...
jaccard = ...
```

## Solution

```python
import pandas as pd

subs = pd.read_csv("data/subscriptions.csv", dtype=str)
hand = pd.read_csv("data/handset_history.csv", dtype=str)

s = subs[subs["msisdn"].isin(CHAIN)].set_index("msisdn").loc[CHAIN].reset_index()
h = hand.merge(s[["msisdn", "imsi"]], on="imsi", how="inner", validate="many_to_one")
imeis = h.groupby("msisdn")["imei"].apply(lambda v: ", ".join(sorted(v.unique())))

ev = calls[calls["target"].isin(CHAIN)]
talk = ev[ev["event_type"] != "data"]
contacts = {n: set(talk.loc[talk["target"] == n, "other"]) for n in CHAIN}

chain = pd.DataFrame({
    "msisdn": CHAIN,
    "start_date": s["start_date"].to_numpy(),
    "end_date": s["end_date"].to_numpy(),
    "imeis": [imeis[n] for n in CHAIN],
    "first_event": [ev.loc[ev["target"] == n, "start_local"].min().strftime("%Y-%m-%d") for n in CHAIN],
    "last_event": [ev.loc[ev["target"] == n, "start_local"].max().strftime("%Y-%m-%d") for n in CHAIN],
    "n_contacts": [len(contacts[n]) for n in CHAIN],
})

order = {n: i for i, n in enumerate(CHAIN)}
per_imei = h.groupby("imei")["msisdn"].apply(lambda v: sorted(set(v), key=order.get))
handsets = (per_imei[per_imei.map(len) > 1].map(", ".join)
                .rename("numbers").reset_index().sort_values("imei").reset_index(drop=True))

starts = pd.to_datetime(s["start_date"])
ends = pd.to_datetime(s["end_date"])
gaps = [int((starts[i + 1] - ends[i]).days) for i in range(3)]

jaccard = [round(len(contacts[a] & contacts[b]) / len(contacts[a] | contacts[b]), 3) for a, b in zip(CHAIN, CHAIN[1:])]
print(chain.to_string())
print(handsets)
print(gaps, jaccard)
```

## Check

```python
c.frame("chain", order=True)
c.frame("handsets", order=True, rows_msg="An IMEI counts when the handset history links it to two or more of the numbers.")
c.value("gaps")
c.value("jaccard", tol=1e-3)
```

## Wrong: gaps from start to start

```python
import pandas as pd
subs = pd.read_csv("data/subscriptions.csv", dtype=str)
hand = pd.read_csv("data/handset_history.csv", dtype=str)
s = subs[subs["msisdn"].isin(CHAIN)].set_index("msisdn").loc[CHAIN].reset_index()
h = hand.merge(s[["msisdn", "imsi"]], on="imsi")
im = h.groupby("msisdn")["imei"].apply(lambda v: ", ".join(sorted(v.unique())))
ev = calls[calls["target"].isin(CHAIN)]
t = ev[ev["event_type"] != "data"]
ct = {n: set(t.loc[t["target"] == n, "other"]) for n in CHAIN}
chain = pd.DataFrame({"msisdn": CHAIN, "start_date": s["start_date"].to_numpy(), "end_date": s["end_date"].to_numpy(), "imeis": [im[n] for n in CHAIN],
                      "first_event": [ev.loc[ev["target"] == n, "start_local"].min().strftime("%Y-%m-%d") for n in CHAIN],
                      "last_event": [ev.loc[ev["target"] == n, "start_local"].max().strftime("%Y-%m-%d") for n in CHAIN], "n_contacts": [len(ct[n]) for n in CHAIN]})
o = {n: i for i, n in enumerate(CHAIN)}
pi = h.groupby("imei")["msisdn"].apply(lambda v: sorted(set(v), key=o.get))
handsets = pi[pi.map(len) > 1].map(", ".join).rename("numbers").reset_index().sort_values("imei").reset_index(drop=True)
st = pd.to_datetime(s["start_date"])
gaps = [int((st[i + 1] - st[i]).days) for i in range(3)]
jaccard = [round(len(ct[a] & ct[b]) / len(ct[a] | ct[b]), 3) for a, b in zip(CHAIN, CHAIN[1:])]
```

## Wrong: subscriptions in file order

```python
import pandas as pd
subs = pd.read_csv("data/subscriptions.csv", dtype=str)
hand = pd.read_csv("data/handset_history.csv", dtype=str)
s = subs[subs["msisdn"].isin(CHAIN)].sort_values("msisdn").reset_index(drop=True)
h = hand.merge(s[["msisdn", "imsi"]], on="imsi")
im = h.groupby("msisdn")["imei"].apply(lambda v: ", ".join(sorted(v.unique())))
ev = calls[calls["target"].isin(CHAIN)]
t = ev[ev["event_type"] != "data"]
ct = {n: set(t.loc[t["target"] == n, "other"]) for n in CHAIN}
chain = pd.DataFrame({"msisdn": CHAIN, "start_date": s["start_date"].to_numpy(), "end_date": s["end_date"].to_numpy(), "imeis": [im[n] for n in CHAIN],
                      "first_event": [ev.loc[ev["target"] == n, "start_local"].min().strftime("%Y-%m-%d") for n in CHAIN],
                      "last_event": [ev.loc[ev["target"] == n, "start_local"].max().strftime("%Y-%m-%d") for n in CHAIN], "n_contacts": [len(ct[n]) for n in CHAIN]})
o = {n: i for i, n in enumerate(CHAIN)}
pi = h.groupby("imei")["msisdn"].apply(lambda v: sorted(set(v), key=o.get))
handsets = pi[pi.map(len) > 1].map(", ".join).rename("numbers").reset_index().sort_values("imei").reset_index(drop=True)
st, en = pd.to_datetime(s["start_date"]), pd.to_datetime(s["end_date"])
gaps = [int((st[i + 1] - en[i]).days) for i in range(3)]
jaccard = [round(len(ct[a] & ct[b]) / len(ct[a] | ct[b]), 3) for a, b in zip(CHAIN, CHAIN[1:])]
```

## Hints

1. A subscription links a number to an IMSI (the SIM card); `handset_history.csv` links an IMSI to the IMEIs (handsets) it was used in.
2. `set_index("msisdn").loc[CHAIN]` puts the rows in the order of a list.
3. A handset shared by two numbers: group the handset history (with the numbers added) by `imei` and keep the IMEIs with more than one number.

## Explanation

Four kinds of evidence point the same way. The subscriptions follow each other with one day in between. The contact sets are identical. Three handsets link the numbers: the first number's phone was used for two days with the second SIM; the third number's phone for one day with the fourth SIM; and the fourth SIM then moved into the second number's phone. A SIM card is cheap and thrown away; a phone is kept.

Here the call records show the same handsets as the handset history, but that is luck: the records only show a handset when the number was active in it, and a SIM that spends a quiet day in another phone leaves no trace there. When a provider can deliver the handset history, use it, and use the records as a check.

None of this says *who* the user is. That is tomorrow.
