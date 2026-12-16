---
file: company_register.csv
title: Company register
group: Money and companies
---
Extract from the chamber of commerce register for all companies with a link to Veldhaven.

| column | meaning |
| --- | --- |
| register_number | Eight-digit key |
| name | Current trade name |
| legal_form | `B.V.`, `Holding B.V.`, `V.O.F.`, `Eenmanszaak` (sole trader) |
| former_name | Previous name, if the name was changed |
| registered_on, dissolved_on | ISO dates; `dissolved_on` empty if active |
| activity_code | Activity code (SBI), for example `4631` wholesale of fruit and vegetables, `5610` restaurants and snack bars, `7711` car rental |
| address_id | Registered address |
