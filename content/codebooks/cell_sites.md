---
file: cell_sites.csv
title: Cell sites
group: Telecom
---
Antenna sites and their cells (sectors) for the whole area. A site usually has three sectors per technology, each pointing in a direction (`azimuth`) with a horizontal opening angle (`beam_width`).

| column | meaning |
| --- | --- |
| cell_id | Cell identifier as it appears in call records |
| site_id | Mast or rooftop the cell is mounted on |
| lac | Location area code |
| technology | `GSM`, `LTE` or `NR` (5G) |
| azimuth | Direction of the sector in degrees from north |
| beam_width | Opening angle in degrees |
| lat, lon | Position of the site, not of the phone |
| valid_from, valid_to | Period in which this `cell_id` was in use |

**Notes.** A cell location says where the antenna is, not where the phone was. Phones do not always use the nearest site.
