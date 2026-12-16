---
file: addresses.csv
title: Addresses
group: People and places
---
Residential and business addresses with coordinates. Business addresses are on the industrial estate De Slikken, Distripark West, the port, and in the centre.

| column | meaning |
| --- | --- |
| address_id | Key |
| street, number, addition | `addition` holds suffixes such as `A`, `bis`, `-3` or `unit 4` |
| postcode, town | Fictional postcodes |
| kind | `residential` or `business` |
| lat, lon | WGS84 decimal degrees |

**Notes.** All coordinates lie in a box in the North Sea (52.0–52.3 N, 3.0–3.6 E), so they cannot be matched to a real address. One building on the Kadeplein is the registered address of many companies.
