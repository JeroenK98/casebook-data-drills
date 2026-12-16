---
id: 70
title: In and out
type: build
lang: python
week: 15
phase: 5
data: [bank_a_transactions.csv, accounts.csv]
skills: [flows per account, ratios, combining indicators]
minutes: 30
---
## New

`col.between(a, b)` is `(col >= a) & (col <= b)`, both ends included by default.

## Task

An account that passes on almost exactly what it receives, quickly, is called a *pass-through* account. Combined with a high share of cash coming in, that is a known pattern in money laundering.

Using the bank A file and the account register:

1. For every account **held at bank A** (`accounts.csv`, `bank == "A"`), compute `total_in` (all amounts received), `total_out` (all amounts paid), `cash_in` (received through `cash deposit`). Accounts that received nothing are left out.
2. Define `flow`: accounts with `total_in` of at least 50,000, with the columns `iban`, `holder_type`, `total_in`, `total_out`, `ratio` (`total_out / total_in`) and `cash_share` (`cash_in / total_in`), amounts rounded to 2 decimals and ratios to 3, sorted by `iban`.
3. Define `flagged`: the sorted list of IBANs in `flow` with a `ratio` between 0.9 and 1.1 **and** a `cash_share` of at least 0.25.

## Starter

```python
import pandas as pd

tx = pd.read_csv("data/bank_a_transactions.csv")
acc = pd.read_csv("data/accounts.csv")

flow = ...
flagged = ...
```

## Solution

```python
import pandas as pd

tx = pd.read_csv("data/bank_a_transactions.csv")
acc = pd.read_csv("data/accounts.csv")

own = acc[acc["bank"] == "A"][["iban", "holder_type"]]

inc = tx.groupby("to_iban")["amount_eur"].sum().rename("total_in")
cash = tx[tx["channel"] == "cash deposit"].groupby("to_iban")["amount_eur"].sum().rename("cash_in")
out = tx.groupby("from_iban")["amount_eur"].sum().rename("total_out")

f = own.set_index("iban").join(inc, how="inner").join(out).join(cash).fillna({"total_out": 0, "cash_in": 0})
f = f[f["total_in"] >= 50000].copy()
f["ratio"] = (f["total_out"] / f["total_in"]).round(3)
f["cash_share"] = (f["cash_in"] / f["total_in"]).round(3)
f[["total_in", "total_out"]] = f[["total_in", "total_out"]].round(2)

flow = f.rename_axis("iban").reset_index()[["iban", "holder_type", "total_in", "total_out", "ratio", "cash_share"]].sort_values("iban").reset_index(drop=True)
flagged = sorted(flow.loc[flow["ratio"].between(0.9, 1.1) & (flow["cash_share"] >= 0.25), "iban"])
print(flow.sort_values("cash_share", ascending=False).head())
print(flagged)
```

## Check

```python
c.frame("flow", tol=1e-3, rows_msg="Only accounts held at bank A, with at least 50,000 received.")
c.collection("flagged")
```

## Wrong: every IBAN in the file

```python
import pandas as pd
tx = pd.read_csv("data/bank_a_transactions.csv")
acc = pd.read_csv("data/accounts.csv")
inc = tx.groupby("to_iban")["amount_eur"].sum().rename("total_in")
cash = tx[tx["channel"] == "cash deposit"].groupby("to_iban")["amount_eur"].sum().rename("cash_in")
out = tx.groupby("from_iban")["amount_eur"].sum().rename("total_out")
f = pd.concat([inc, out, cash], axis=1).fillna(0)
f = f[f["total_in"] >= 50000].join(acc.set_index("iban")["holder_type"])
f["ratio"] = (f["total_out"] / f["total_in"]).round(3)
f["cash_share"] = (f["cash_in"] / f["total_in"]).round(3)
f[["total_in", "total_out"]] = f[["total_in", "total_out"]].round(2)
flow = f.rename_axis("iban").reset_index()[["iban", "holder_type", "total_in", "total_out", "ratio", "cash_share"]].sort_values("iban").reset_index(drop=True)
flagged = sorted(flow.loc[flow["ratio"].between(0.9, 1.1) & (flow["cash_share"] >= 0.25), "iban"])
```

## Wrong: accounts without cash dropped

```python
import pandas as pd
tx = pd.read_csv("data/bank_a_transactions.csv")
acc = pd.read_csv("data/accounts.csv")
own = acc[acc["bank"] == "A"][["iban", "holder_type"]]
inc = tx.groupby("to_iban")["amount_eur"].sum().rename("total_in")
cash = tx[tx["channel"] == "cash deposit"].groupby("to_iban")["amount_eur"].sum().rename("cash_in")
out = tx.groupby("from_iban")["amount_eur"].sum().rename("total_out")
f = own.set_index("iban").join(inc, how="inner").join(out).join(cash, how="inner")
f = f[f["total_in"] >= 50000].copy()
f["ratio"] = (f["total_out"] / f["total_in"]).round(3)
f["cash_share"] = (f["cash_in"] / f["total_in"]).round(3)
f[["total_in", "total_out"]] = f[["total_in", "total_out"]].round(2)
flow = f.rename_axis("iban").reset_index()[["iban", "holder_type", "total_in", "total_out", "ratio", "cash_share"]].sort_values("iban").reset_index(drop=True)
flagged = sorted(flow.loc[flow["ratio"].between(0.9, 1.1) & (flow["cash_share"] >= 0.25), "iban"])
```

## Hints

1. Bank A's file also contains accounts at other banks, as counterparties. Their totals are incomplete: you only see their transactions *with* bank A customers.
2. Compute three Series (in, out, cash in), each indexed by IBAN, and join them onto the list of bank A accounts.
3. `fillna(0)` for out and cash: an account that never paid out has paid out 0, not "unknown".

## Explanation

The first wrong answer is the important one. A bank's export shows its own customers completely, but other banks' customers only partly. Their ratios are meaningless, and a large company at another bank can look like a pass-through account simply because you see one side of its business. Know which accounts your source covers completely.

Each indicator alone flags innocent accounts: many companies pass on most of what they earn, and a snack bar takes in cash. Together, the two indicators leave one account. That is how indicators should be used: to rank and select for closer reading, not as proof.
