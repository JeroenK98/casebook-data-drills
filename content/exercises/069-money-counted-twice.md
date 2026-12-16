---
id: 69
title: Money counted twice
type: fix
lang: python
week: 15
phase: 5
data: [bank_a_transactions.csv, bank_b_transactions.csv]
skills: [combining sources, deduplication by reference, harmonising formats]
minutes: 25
---
## Task

A colleague needed the total amount **received** in 2026 by account `NL79KUST7059947815` (held at bank B), from both bank exports together. Their script combines the two files and adds up everything paid to that account.

The number is too high. Fix the script so that `total_received` (rounded to 2 decimals) and `per_sender` (columns `from_iban` and `amount`, rounded to 2 decimals, sorted by `amount` from high to low, then `from_iban`) are right.

## Starter

```python
import pandas as pd

a = pd.read_csv("data/bank_a_transactions.csv")
b = pd.read_csv("data/bank_b_transactions.csv", sep=";", dtype=str)

amount_b = b["Bedrag"].str.replace(".", "", regex=False).str.replace(",", ".", regex=False).astype(float)
B = pd.DataFrame({
    "transaction_id": b["Referentie"],
    "from_iban": b["Tegenrekening"].where(b["Af_Bij"] == "Bij", b["Rekening"]),
    "to_iban": b["Rekening"].where(b["Af_Bij"] == "Bij", b["Tegenrekening"]),
    "amount_eur": amount_b,
})
A = a[["transaction_id", "from_iban", "to_iban", "amount_eur"]]

both = pd.concat([A, B], ignore_index=True)
mine = both[both["to_iban"] == "NL79KUST7059947815"]
total_received = round(mine["amount_eur"].sum(), 2)
per_sender = (mine.groupby("from_iban")["amount_eur"].sum().round(2)
                  .reset_index(name="amount")
                  .sort_values(["amount", "from_iban"], ascending=[False, True]))
print(total_received)
```

## Solution

```python
import pandas as pd

a = pd.read_csv("data/bank_a_transactions.csv")
b = pd.read_csv("data/bank_b_transactions.csv", sep=";", dtype=str)

amount_b = b["Bedrag"].str.replace(".", "", regex=False).str.replace(",", ".", regex=False).astype(float)
B = pd.DataFrame({
    "transaction_id": b["Referentie"],
    "from_iban": b["Tegenrekening"].where(b["Af_Bij"] == "Bij", b["Rekening"]),
    "to_iban": b["Rekening"].where(b["Af_Bij"] == "Bij", b["Tegenrekening"]),
    "amount_eur": amount_b,
})
A = a[["transaction_id", "from_iban", "to_iban", "amount_eur"]]

both = pd.concat([A, B], ignore_index=True)
print(both["transaction_id"].duplicated().sum(), "transactions are in both files")
both = both.drop_duplicates("transaction_id")

mine = both[both["to_iban"] == "NL79KUST7059947815"]
total_received = round(mine["amount_eur"].sum(), 2)
per_sender = (mine.groupby("from_iban")["amount_eur"].sum().round(2)
                  .reset_index(name="amount")
                  .sort_values(["amount", "from_iban"], ascending=[False, True]))
print(total_received)
```

## Check

```python
c.value("total_received", tol=1e-6, msg="A transfer between the two banks is in both exports.")
c.frame("per_sender", order=True, tol=1e-6)
```

## Wrong: bank B only

```python
import pandas as pd
b = pd.read_csv("data/bank_b_transactions.csv", sep=";", dtype=str)
v = b["Bedrag"].str.replace(".", "", regex=False).str.replace(",", ".", regex=False).astype(float)
mine = b[(b["Rekening"] == "NL79KUST7059947815") & (b["Af_Bij"] == "Bij")].assign(amount_eur=v)
total_received = round(mine["amount_eur"].sum(), 2)
per_sender = mine.groupby(mine["Tegenrekening"].rename("from_iban"))["amount_eur"].sum().round(2).reset_index(name="amount").sort_values(["amount", "from_iban"], ascending=[False, True])
total_received = total_received - 0.01
```

## Hints

1. When money goes from an account at bank A to an account at bank B, both banks record it.
2. Bank B's `Referentie` is the same identifier as bank A's `transaction_id`. How many identifiers occur twice in `both`?
3. `drop_duplicates("transaction_id")` before summing.

## Explanation

Every transfer between the two banks appears in both exports, once as money leaving and once as money arriving. Combine the files without removing those, and every such transfer counts twice. Here that is most of the money this account received.

Deduplication across sources needs a shared identifier. Here the banks happen to share one; often they do not, and you have to match on amount, date and both account numbers, with a tolerance for time differences and the risk of two genuine identical payments. Whenever you combine sources that can overlap, count the overlap before deciding what to do about it.
