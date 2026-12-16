---
file: bank_b_transactions.csv
title: Transactions, bank B
group: Money and companies
---
Statement lines of all bank B accounts, January to June 2026, exported in the bank's own Dutch format. **Semicolon-separated.** A transaction between two bank B accounts appears twice: once as `Af` (debit) on one account, once as `Bij` (credit) on the other.

| column | meaning |
| --- | --- |
| Datum | Date, `dd-mm-yyyy` |
| Tijd | Time, `HH:MM` |
| Rekening | The bank B account this line belongs to |
| Tegenrekening | The other account; empty for cash |
| Naam_tegenpartij | Name of the other party |
| Af_Bij | `Af` = money out, `Bij` = money in |
| Bedrag | Amount, Dutch notation: `1.234,56` |
| Mutatiesoort | Kind of transaction, in Dutch |
| Omschrijving | Description |
| Referentie | Transaction reference, the same as `transaction_id` at bank A |
