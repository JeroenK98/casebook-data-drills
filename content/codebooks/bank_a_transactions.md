---
file: bank_a_transactions.csv
title: Transactions, bank A
group: Money and companies
---
All transactions from January to June 2026 in which at least one account of bank A is involved. One row per transaction.

| column | meaning |
| --- | --- |
| transaction_id | Key, shared with bank B where a transaction crosses banks |
| timestamp | Local time |
| from_iban, to_iban | Empty for cash deposits (no sender) and cash withdrawals (no receiver) |
| amount_eur | Always positive |
| channel | `transfer`, `direct debit`, `card`, `atm`, `cash deposit`, `card settlement`, `international transfer`, `reversal` |
| description | Free text as entered by the payer or the bank |
| from_name, to_name | Account holder names as known to the bank |

**Notes.** Reversals (`STORNO`) undo an earlier transaction and point the money back.
