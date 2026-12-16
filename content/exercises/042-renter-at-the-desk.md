---
id: 42
title: The renter at the desk
type: build
lang: python
week: 8
phase: 3
data: [vehicle_rentals.csv, persons.csv]
skills: [matching on name and date of birth, date formats, string normalising]
minutes: 30
---
## Task

A rental contract records the renter's name the way the clerk typed it (`VAN BEEK, Milan`, `E. Verhoeven`, `rik kaya`) and their date of birth as `dd-mm-yyyy`. Link every contract to a person in `persons.csv`.

Matching rule: a person matches a contract if

- their `date_of_birth` equals the renter's date of birth, **and**
- their `last_name`, in lower case, occurs in the renter's name in lower case.

Define:

- `linked`: one row per contract, with the columns `contract_no` and `person_id`. `person_id` is empty if no person or more than one person matches.
- `n_none` and `n_ambiguous`: the number of contracts with no match and with more than one match.
- `top_renters`: a DataFrame with columns `person_id` and `n_contracts` for persons with at least 3 contracts, sorted by `n_contracts` from high to low, then by `person_id`.

## Starter

```python
import pandas as pd

rent = pd.read_csv("data/vehicle_rentals.csv", dtype=str)
persons = pd.read_csv("data/persons.csv", dtype=str)
print(rent[["renter_name", "renter_date_of_birth"]].head(10))

linked = ...
n_none = ...
n_ambiguous = ...
top_renters = ...
```

## Solution

```python
import pandas as pd

rent = pd.read_csv("data/vehicle_rentals.csv", dtype=str)
persons = pd.read_csv("data/persons.csv", dtype=str)

rent["dob"] = pd.to_datetime(rent["renter_date_of_birth"], format="%d-%m-%Y").dt.strftime("%Y-%m-%d")
rent["name_lc"] = rent["renter_name"].str.lower()

cand = rent.merge(persons[["person_id", "last_name", "date_of_birth"]],
                  left_on="dob", right_on="date_of_birth", how="left")
ok = [isinstance(ln, str) and ln.lower() in name for ln, name in zip(cand["last_name"], cand["name_lc"])]
hits = cand[ok]

n_hits = hits.groupby("contract_no").size()
unique = hits[hits["contract_no"].map(n_hits) == 1][["contract_no", "person_id"]]
linked = rent[["contract_no"]].merge(unique, on="contract_no", how="left", validate="one_to_one")

n_ambiguous = int((n_hits > 1).sum())
n_none = int(len(rent) - len(n_hits))

counts = linked.dropna().groupby("person_id").size().reset_index(name="n_contracts")
top_renters = (counts[counts["n_contracts"] >= 3]
               .sort_values(["n_contracts", "person_id"], ascending=[False, True]))
print(n_none, n_ambiguous)
print(top_renters)
```

## Check

```python
c.frame("linked", cols=["contract_no", "person_id"], rows_msg="One row per contract.")
c.value("n_none")
c.value("n_ambiguous")
c.frame("top_renters", order=True)
```

## Wrong: date of birth compared as typed

```python
import pandas as pd
rent = pd.read_csv("data/vehicle_rentals.csv", dtype=str)
persons = pd.read_csv("data/persons.csv", dtype=str)
cand = rent.merge(persons, left_on="renter_date_of_birth", right_on="date_of_birth", how="left")
ok = [isinstance(l, str) and l.lower() in n.lower() for l, n in zip(cand["last_name"], cand["renter_name"])]
hits = cand[ok]
nh = hits.groupby("contract_no").size()
linked = rent[["contract_no"]].merge(hits[hits["contract_no"].map(nh) == 1][["contract_no", "person_id"]], on="contract_no", how="left")
n_ambiguous = int((nh > 1).sum())
n_none = int(len(rent) - len(nh))
cnt = linked.dropna().groupby("person_id").size().reset_index(name="n_contracts")
top_renters = cnt[cnt["n_contracts"] >= 3].sort_values(["n_contracts", "person_id"], ascending=[False, True])
```

## Wrong: name matched on the first word

```python
import pandas as pd
rent = pd.read_csv("data/vehicle_rentals.csv", dtype=str)
persons = pd.read_csv("data/persons.csv", dtype=str)
rent["dob"] = pd.to_datetime(rent["renter_date_of_birth"], format="%d-%m-%Y").dt.strftime("%Y-%m-%d")
cand = rent.merge(persons, left_on="dob", right_on="date_of_birth", how="left")
ok = [isinstance(l, str) and l.lower().split()[-1] == n.lower().replace(",", "").split()[-1] for l, n in zip(cand["last_name"], cand["renter_name"])]
hits = cand[ok]
nh = hits.groupby("contract_no").size()
linked = rent[["contract_no"]].merge(hits[hits["contract_no"].map(nh) == 1][["contract_no", "person_id"]], on="contract_no", how="left")
n_ambiguous = int((nh > 1).sum())
n_none = int(len(rent) - len(nh))
cnt = linked.dropna().groupby("person_id").size().reset_index(name="n_contracts")
top_renters = cnt[cnt["n_contracts"] >= 3].sort_values(["n_contracts", "person_id"], ascending=[False, True])
```

## Hints

1. Convert the renter's date of birth to the format in `persons` first (`yyyy-mm-dd`).
2. Merge on the date of birth: that gives every person born that day as a candidate. Then keep candidates whose last name occurs in the renter's name.
3. Count the remaining candidates per contract: 0 means no match, 1 a link, more than 1 ambiguous.

## Explanation

Date of birth narrows 2,500 people down to one or two; the name check then decides. Neither is enough alone: names are typed in many ways, and several people share a birthday (183 shared dates in this population). Together they are strong, but not proof. A contract matched this way is a lead to be confirmed with the copy of the ID that the rental branch keeps.

Pay attention to the contracts that do **not** match. A renter with a name and date of birth that fit nobody in the register may have used someone else's papers, or invented details. In a real file, those few rows can be the most important.
