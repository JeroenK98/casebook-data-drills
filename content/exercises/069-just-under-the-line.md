---
id: 69
title: Just under the line
type: build
lang: sql
week: 14
phase: 5
data: [bank_a_transactions.csv]
skills: [aggregation with conditions, ratios in SQL, HAVING]
minutes: 25
---
## Task

Banks must report cash deposits of €10,000 or more. Someone who wants to avoid that may deposit amounts **just under** the limit, again and again. This is called *structuring*.

From the table `tx` (bank A), take all transactions with `channel = 'cash deposit'`. For every receiving account (`to_iban`) with at least 5 cash deposits, return:

- `to_iban`, `to_name`;
- `n_deposits` and `total` (rounded to 2 decimals);
- `n_near`: deposits from 9,000 up to (not including) 10,000;
- `share_near`: `n_near / n_deposits`, rounded to 2 decimals;
- `n_round`: deposits that are a whole multiple of 50 euros;

sorted by `share_near` from high to low, then `to_iban`.

## Setup

```python
import sqlite3
import pandas as pd

con = sqlite3.connect(":memory:")
pd.read_csv("data/bank_a_transactions.csv").to_sql("tx", con, index=False)
```

## Starter

```sql
SELECT to_iban, to_name, COUNT(*) AS n_deposits
FROM tx
WHERE channel = 'cash deposit'
GROUP BY to_iban
```

## Solution

```sql
SELECT to_iban,
       MAX(to_name) AS to_name,
       COUNT(*) AS n_deposits,
       ROUND(SUM(amount_eur), 2) AS total,
       SUM(CASE WHEN amount_eur >= 9000 AND amount_eur < 10000 THEN 1 ELSE 0 END) AS n_near,
       ROUND(1.0 * SUM(CASE WHEN amount_eur >= 9000 AND amount_eur < 10000 THEN 1 ELSE 0 END) / COUNT(*), 2) AS share_near,
       SUM(CASE WHEN amount_eur = CAST(amount_eur / 50 AS INTEGER) * 50 THEN 1 ELSE 0 END) AS n_round
FROM tx
WHERE channel = 'cash deposit'
GROUP BY to_iban
HAVING COUNT(*) >= 5
ORDER BY share_near DESC, to_iban
```

## Check

```python
c.frame("result", order=True, tol=1e-3)
```

## Wrong: integer division

```sql
SELECT to_iban, MAX(to_name) AS to_name, COUNT(*) AS n_deposits, ROUND(SUM(amount_eur), 2) AS total,
       SUM(CASE WHEN amount_eur >= 9000 AND amount_eur < 10000 THEN 1 ELSE 0 END) AS n_near,
       SUM(CASE WHEN amount_eur >= 9000 AND amount_eur < 10000 THEN 1 ELSE 0 END) / COUNT(*) AS share_near,
       SUM(CASE WHEN amount_eur = CAST(amount_eur / 50 AS INTEGER) * 50 THEN 1 ELSE 0 END) AS n_round
FROM tx
WHERE channel = 'cash deposit'
GROUP BY to_iban
HAVING COUNT(*) >= 5
ORDER BY share_near DESC, to_iban
```

## Wrong: filtered before counting

```sql
SELECT to_iban, MAX(to_name) AS to_name, COUNT(*) AS n_deposits, ROUND(SUM(amount_eur), 2) AS total,
       COUNT(*) AS n_near,
       1.0 AS share_near,
       SUM(CASE WHEN amount_eur = CAST(amount_eur / 50 AS INTEGER) * 50 THEN 1 ELSE 0 END) AS n_round
FROM tx
WHERE channel = 'cash deposit' AND amount_eur >= 9000 AND amount_eur < 10000
GROUP BY to_iban
HAVING COUNT(*) >= 5
ORDER BY share_near DESC, to_iban
```

## Hints

1. Counting with a condition: `SUM(CASE WHEN ... THEN 1 ELSE 0 END)`.
2. In SQLite, an integer divided by an integer is an integer: `9 / 23` is `0`. Multiply by `1.0` first.
3. A multiple of 50: the amount equals itself rounded down to a multiple of 50, `CAST(amount_eur / 50 AS INTEGER) * 50`.

## Explanation

Two accounts receive a lot of cash. One is a snack bar, whose deposits are spread over the whole range, as daily takings are; some happen to fall just under ten thousand. The other, an importer of fresh produce, makes every one of its deposits just under the line, always in multiples of 50 euros, and only since February.

A business that handles cash is not suspicious for that reason. The *shape* of the deposits is what matters: how they cluster, how round they are, how regularly they come, and whether that fits the business. A wholesale fruit importer is normally paid by bank transfer.

Note the integer division trap: SQLite silently gives 0 for `n_near / n_deposits`, and every share becomes 0 or 1.
