---
file: persons.csv
title: Persons
group: People and places
---
The population register of Veldhaven, Oostmeer and Kreek: one row per resident aged 18 or over. Every other dataset that names a person refers back to `person_id`, but only this register carries the reference spelling of names.

| column | meaning |
| --- | --- |
| person_id | Key, `P` followed by five digits |
| first_name, last_name | As registered. Particles such as *van der* are part of `last_name` |
| sex | `M` or `F` |
| date_of_birth | ISO date |
| address_id | Home address, see `addresses.csv` |

**Notes.** Several people share an address (households). Other sources spell names differently: upper case, initials only, reversed order.
