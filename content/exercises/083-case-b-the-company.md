---
id: 83
title: "Case B, day 1: the company"
type: build
lang: python
week: 17
phase: 6
case: B
day: 1
data: [company_register.csv, company_officers.csv, persons.csv, accounts.csv, vehicle_register.csv, bank_a_transactions.csv]
skills: [company profile, combining registers, payments to persons]
minutes: 40
---
## Task

Read the briefing of Case B first. Build a profile of *Kreekhof Fresh Trading B.V.* (register number `72794893`).

1. `officers`: everyone who was **ever** an officer, with `person_id`, `first_name`, `last_name`, `role`, `from_date` and `to_date`, sorted by `from_date`, then `person_id`.
2. `boards`: for each of these officers, `n_other`: the number of **other** companies of which they were ever an officer (0 if none); columns `person_id` and `n_other`, in the order of `officers`.
3. `n_at_address`: the number of other companies registered at the company's address.
4. `ibans` and `vehicles`: sorted lists of the accounts held and the vehicles kept by the company.
5. `payees`: the company's outgoing **transfers** (`channel` `transfer`) to accounts held by **persons**, per person: `person_id`, `first_name`, `last_name`, `n`, `total` (rounded to 2 decimals) and `descriptions` (the different descriptions, sorted alphabetically, joined with `", "`); sorted by `total` from high to low.

## Starter

```python
import pandas as pd

reg = pd.read_csv("data/company_register.csv", dtype=str)
off = pd.read_csv("data/company_officers.csv", dtype=str)
per = pd.read_csv("data/persons.csv", dtype=str)
acc = pd.read_csv("data/accounts.csv", dtype=str)
veh = pd.read_csv("data/vehicle_register.csv", dtype=str)
tx = pd.read_csv("data/bank_a_transactions.csv")
KF = "72794893"

officers = ...
boards = ...
n_at_address = ...
ibans = ...
vehicles = ...
payees = ...
```

## Solution

```python
import pandas as pd

reg = pd.read_csv("data/company_register.csv", dtype=str)
off = pd.read_csv("data/company_officers.csv", dtype=str)
per = pd.read_csv("data/persons.csv", dtype=str)
acc = pd.read_csv("data/accounts.csv", dtype=str)
veh = pd.read_csv("data/vehicle_register.csv", dtype=str)
tx = pd.read_csv("data/bank_a_transactions.csv")
KF = "72794893"

names = per[["person_id", "first_name", "last_name"]]

officers = (off[off["register_number"] == KF]
            .merge(names, on="person_id", how="left", validate="many_to_one")
            [["person_id", "first_name", "last_name", "role", "from_date", "to_date"]]
            .sort_values(["from_date", "person_id"]).reset_index(drop=True))

elsewhere = (off[off["person_id"].isin(officers["person_id"]) & (off["register_number"] != KF)]
             .groupby("person_id")["register_number"].nunique())
boards = officers[["person_id"]].assign(n_other=officers["person_id"].map(elsewhere).fillna(0).astype(int))

address = reg.loc[reg["register_number"] == KF, "address_id"].iloc[0]
n_at_address = int(((reg["address_id"] == address) & (reg["register_number"] != KF)).sum())

ibans = sorted(acc.loc[(acc["holder_type"] == "company") & (acc["holder_id"] == KF), "iban"])
vehicles = sorted(veh.loc[(veh["keeper_type"] == "company") & (veh["keeper_id"] == KF), "plate"])

out = tx[tx["from_iban"].isin(ibans) & (tx["channel"] == "transfer")]
persons_acc = acc[acc["holder_type"] == "person"][["iban", "holder_id"]]
paid = out.merge(persons_acc, left_on="to_iban", right_on="iban", how="inner", validate="many_to_one")
payees = (paid.groupby("holder_id")
              .agg(n=("amount_eur", "size"), total=("amount_eur", "sum"),
                   descriptions=("description", lambda s: ", ".join(sorted(s.unique()))))
              .reset_index().rename(columns={"holder_id": "person_id"})
              .merge(names, on="person_id", how="left")
              [["person_id", "first_name", "last_name", "n", "total", "descriptions"]])
payees["total"] = payees["total"].round(2)
payees = payees.sort_values(["total", "person_id"], ascending=[False, True]).reset_index(drop=True)
print(officers)
print(boards)
print(n_at_address, ibans, vehicles)
print(payees.to_string())
```

## Check

```python
c.frame("officers", order=True, rows_msg="Everyone who was ever an officer, also those who left.")
c.frame("boards", order=True)
c.value("n_at_address", msg="Count the other companies, not the company itself.")
c.collection("ibans")
c.collection("vehicles")
c.frame("payees", order=True, tol=0.005)
```

## Wrong: current officers only

```python
import pandas as pd
reg = pd.read_csv("data/company_register.csv", dtype=str)
off = pd.read_csv("data/company_officers.csv", dtype=str)
per = pd.read_csv("data/persons.csv", dtype=str)
acc = pd.read_csv("data/accounts.csv", dtype=str)
veh = pd.read_csv("data/vehicle_register.csv", dtype=str)
tx = pd.read_csv("data/bank_a_transactions.csv")
KF = "72794893"
nm = per[["person_id", "first_name", "last_name"]]
officers = off[(off["register_number"] == KF) & off["to_date"].isna()].merge(nm, on="person_id")[["person_id", "first_name", "last_name", "role", "from_date", "to_date"]].sort_values(["from_date", "person_id"]).reset_index(drop=True)
el = off[off["person_id"].isin(officers["person_id"]) & (off["register_number"] != KF)].groupby("person_id")["register_number"].nunique()
boards = officers[["person_id"]].assign(n_other=officers["person_id"].map(el).fillna(0).astype(int))
a = reg.loc[reg["register_number"] == KF, "address_id"].iloc[0]
n_at_address = int(((reg["address_id"] == a) & (reg["register_number"] != KF)).sum())
ibans = sorted(acc.loc[(acc["holder_type"] == "company") & (acc["holder_id"] == KF), "iban"])
vehicles = sorted(veh.loc[(veh["keeper_type"] == "company") & (veh["keeper_id"] == KF), "plate"])
o = tx[tx["from_iban"].isin(ibans) & (tx["channel"] == "transfer")].merge(acc[acc["holder_type"] == "person"][["iban", "holder_id"]], left_on="to_iban", right_on="iban")
payees = o.groupby("holder_id").agg(n=("amount_eur", "size"), total=("amount_eur", "sum"), descriptions=("description", lambda s: ", ".join(sorted(s.unique())))).reset_index().rename(columns={"holder_id": "person_id"}).merge(nm, on="person_id")[["person_id", "first_name", "last_name", "n", "total", "descriptions"]]
payees["total"] = payees["total"].round(2)
payees = payees.sort_values(["total", "person_id"], ascending=[False, True]).reset_index(drop=True)
```

## Wrong: payees matched on the name in the transaction

```python
import pandas as pd
reg = pd.read_csv("data/company_register.csv", dtype=str)
off = pd.read_csv("data/company_officers.csv", dtype=str)
per = pd.read_csv("data/persons.csv", dtype=str)
acc = pd.read_csv("data/accounts.csv", dtype=str)
veh = pd.read_csv("data/vehicle_register.csv", dtype=str)
tx = pd.read_csv("data/bank_a_transactions.csv")
KF = "72794893"
nm = per[["person_id", "first_name", "last_name"]]
officers = off[off["register_number"] == KF].merge(nm, on="person_id")[["person_id", "first_name", "last_name", "role", "from_date", "to_date"]].sort_values(["from_date", "person_id"]).reset_index(drop=True)
el = off[off["person_id"].isin(officers["person_id"]) & (off["register_number"] != KF)].groupby("person_id")["register_number"].nunique()
boards = officers[["person_id"]].assign(n_other=officers["person_id"].map(el).fillna(0).astype(int))
a = reg.loc[reg["register_number"] == KF, "address_id"].iloc[0]
n_at_address = int(((reg["address_id"] == a) & (reg["register_number"] != KF)).sum())
ibans = sorted(acc.loc[(acc["holder_type"] == "company") & (acc["holder_id"] == KF), "iban"])
vehicles = sorted(veh.loc[(veh["keeper_type"] == "company") & (veh["keeper_id"] == KF), "plate"])
o = tx[tx["from_iban"].isin(ibans) & (tx["channel"] == "transfer")].copy()
o["last_name"] = o["to_name"].str.split(". ", n=1, regex=False).str[1]
o["initial"] = o["to_name"].str[0]
p2 = per.assign(initial=per["first_name"].str[0])
m = o.merge(p2, on=["initial", "last_name"], how="inner")
payees = m.groupby("person_id").agg(n=("amount_eur", "size"), total=("amount_eur", "sum"), descriptions=("description", lambda s: ", ".join(sorted(s.unique())))).reset_index().merge(nm, on="person_id")[["person_id", "first_name", "last_name", "n", "total", "descriptions"]]
payees["total"] = payees["total"].round(2)
payees = payees.sort_values(["total", "person_id"], ascending=[False, True]).reset_index(drop=True)
```

## Hints

1. Officers: filter `company_officers` on the register number, without looking at `to_date`, and merge with `persons` for the names.
2. Accounts and vehicles have a holder or keeper *type* and *id*: the company is `holder_type == "company"` with `holder_id == "72794893"`.
3. For the payees, link the receiving IBAN to `accounts.csv`, not the name in the transaction: "M. Bakker" is not unique in a city.

## Explanation

The profile is short, and every line of it matters. The company was founded by one person who left after six weeks and handed over to someone who directs a dozen other companies from a business-centre address: a classic straw director. It keeps one account and one car, the black car from Case A.

The payments to persons are the core. Four private persons receive regular round amounts under vague descriptions ("advice", "loan", "advance", "hours", "board fee"). One of them is the straw director; the other three you know from earlier phases: a straddle carrier driver, a warehouse worker and a shipping planner. None of them works for the company.

The second wrong answer is a mistake that is easy to make and hard to notice: matching on the name as typed in the transaction. Initials and surnames are not unique; the account number is. Here the name match finds more people than there are, with payments attributed to strangers.
