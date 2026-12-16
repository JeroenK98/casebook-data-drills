---
id: 28
title: Dutch amounts
type: build
lang: python
week: 6
phase: 2
data: [bank_b_transactions.csv]
skills: [str.replace, numeric conversion, signs]
minutes: 25
---
## Task

Bank B exports in a Dutch format: semicolons, dates as `dd-mm-yyyy`, amounts like `1.220,66` (a point for thousands, a comma for decimals) and the direction in a separate column `Af_Bij` (`Af` = money out, `Bij` = money in).

Load the file and add a column `amount` with the **signed** amount as a float: negative for `Af`, positive for `Bij`. Then define:

- `n_rows`: the number of transactions;
- `total_in` and `total_out`: for account `NL17KUST0278272792`, the total received and the total paid (both as positive numbers, rounded to 2 decimals);
- `largest`: the largest single amount (as a positive number) anywhere in the file;
- `balance`: for that same account, a DataFrame with columns `month` (text, `yyyy-mm`) and `net` (the sum of signed amounts that month, rounded to 2 decimals), sorted by month.

## Starter

```python
import pandas as pd

b = pd.read_csv("data/bank_b_transactions.csv", sep=";", dtype=str)
print(b.head())

n_rows = ...
total_in = ...
total_out = ...
largest = ...
balance = ...
```

## Solution

```python
import pandas as pd

b = pd.read_csv("data/bank_b_transactions.csv", sep=";", dtype=str)

value = b["Bedrag"].str.replace(".", "", regex=False).str.replace(",", ".", regex=False).astype(float)
b["amount"] = value.where(b["Af_Bij"] == "Bij", -value)
b["date"] = pd.to_datetime(b["Datum"], format="%d-%m-%Y")

n_rows = len(b)
acc = b[b["Rekening"] == "NL17KUST0278272792"]
total_in = round(acc.loc[acc["amount"] > 0, "amount"].sum(), 2)
total_out = round(-acc.loc[acc["amount"] < 0, "amount"].sum(), 2)
largest = b["amount"].abs().max()

balance = (acc.groupby(acc["date"].dt.strftime("%Y-%m"))["amount"].sum().round(2)
              .rename_axis("month").reset_index(name="net"))
print(n_rows, total_in, total_out, largest)
print(balance)
```

## Check

```python
c.value("n_rows")
c.value("total_in", tol=0.01, msg="Check how you convert the amounts, and which direction `Bij` is.")
c.value("total_out", tol=0.01, msg="`Af` is money going out.")
c.value("largest", tol=0.01)
c.frame("balance", tol=0.01)
```

## Wrong: amounts over a thousand lost

```python
import pandas as pd
b = pd.read_csv("data/bank_b_transactions.csv", sep=";", dtype=str)
v = pd.to_numeric(b["Bedrag"].str.replace(",", ".", regex=False), errors="coerce")
b["amount"] = v.where(b["Af_Bij"] == "Bij", -v)
n_rows = len(b)
acc = b[b["Rekening"] == "NL17KUST0278272792"]
total_in = round(acc.loc[acc["amount"] > 0, "amount"].sum(), 2)
total_out = round(-acc.loc[acc["amount"] < 0, "amount"].sum(), 2)
largest = b["amount"].abs().max()
balance = acc.groupby(pd.to_datetime(acc["Datum"], format="%d-%m-%Y").dt.strftime("%Y-%m"))["amount"].sum().round(2).rename_axis("month").reset_index(name="net")
```

## Wrong: replacements in the wrong order

```python
import pandas as pd
b = pd.read_csv("data/bank_b_transactions.csv", sep=";", dtype=str)
v = b["Bedrag"].str.replace(",", ".", regex=False).str.replace(".", "", regex=False).astype(float)
b["amount"] = v.where(b["Af_Bij"] == "Bij", -v)
n_rows = len(b)
acc = b[b["Rekening"] == "NL17KUST0278272792"]
total_in = round(acc.loc[acc["amount"] > 0, "amount"].sum(), 2)
total_out = round(-acc.loc[acc["amount"] < 0, "amount"].sum(), 2)
largest = b["amount"].abs().max()
balance = acc.groupby(pd.to_datetime(acc["Datum"], format="%d-%m-%Y").dt.strftime("%Y-%m"))["amount"].sum().round(2).rename_axis("month").reset_index(name="net")
```

## Wrong: Af and Bij mixed up

```python
import pandas as pd
b = pd.read_csv("data/bank_b_transactions.csv", sep=";", dtype=str)
v = b["Bedrag"].str.replace(".", "", regex=False).str.replace(",", ".", regex=False).astype(float)
b["amount"] = v.where(b["Af_Bij"] == "Af", -v)
n_rows = len(b)
acc = b[b["Rekening"] == "NL17KUST0278272792"]
total_in = round(acc.loc[acc["amount"] > 0, "amount"].sum(), 2)
total_out = round(-acc.loc[acc["amount"] < 0, "amount"].sum(), 2)
largest = b["amount"].abs().max()
balance = acc.groupby(pd.to_datetime(acc["Datum"], format="%d-%m-%Y").dt.strftime("%Y-%m"))["amount"].sum().round(2).rename_axis("month").reset_index(name="net")
```

## Hints

1. First remove the thousands separator (`.`), then turn the decimal comma into a point. The order matters.
2. Use `regex=False` with `str.replace`: in a regular expression, `.` means "any character".
3. `value.where(condition, -value)` keeps the value where the condition holds and uses `-value` elsewhere.

## Explanation

`1.220,66` is one thousand two hundred and twenty euros. Read naively, it becomes 1.22, or an error, or (with `errors="coerce"`) an empty value that silently drops out of every sum. Totals then look plausible and are far too low, because the large amounts are exactly the ones that disappear.

`pd.read_csv(..., decimal=",", thousands=".")` handles this format directly when you know it in advance. Doing it by hand, as here, makes you look at the column, which is worth doing once for every new source.

Dates such as `05-03-2026` are 5 March. Letting pandas guess may give you 3 May, and for days up to 12 there is no error to warn you.
