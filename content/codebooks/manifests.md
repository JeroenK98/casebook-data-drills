---
file: manifests.csv
title: Cargo manifests
group: Port and logistics
---
One line per import container discharged in Veldhaven, from the shipping lines' cargo declarations.

| column | meaning |
| --- | --- |
| container | Container number, ISO 6346: owner code (4 letters), serial (6 digits), check digit |
| bill_of_lading | Transport document; one bill can cover several containers |
| call_id, vessel, voyage | The vessel call that brought the container |
| shipper | Sender abroad |
| consignee | Receiver, as typed in the declaration |
| notify_party | Party to inform on arrival |
| origin_country | ISO country code |
| port_of_loading | UN/LOCODE |
| goods_description | Free text |
| hs_code | Customs commodity code (six digits) |
| container_type | `22G1` 20 ft dry, `45G1` 40 ft high cube dry, `40G1` 40 ft dry, `45R1` 40 ft high cube reefer |
| declared_gross_kg | Declared weight of cargo plus container |
| seal | Seal number |
