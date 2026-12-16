# Syllabus

Ninety-two sessions over eighteen weeks, about five a week. Types: **B** build, **F** fix, **P** predict, **T** translate, **W** brief (write). Language: py = Python, sql = SQL (SQLite).

## Phase I: Foundations (weeks 1–3)

One table at a time. Reading, selecting, filtering, counting, grouping.

| # | Type | Lang | Title | Data | Skills | Typical error tested |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | B | py | A first look at call records | cdr_provider_a | `read_csv`, `shape`, `dtypes`, `nunique` | counting rows instead of distinct values |
| 2 | B | sql | Long calls of one number | cdr_provider_a | `SELECT`, `WHERE`, `ORDER BY` | `=` on text with different case; `>` vs `>=` |
| 3 | B | py | What kind of traffic? | cdr_provider_a | `value_counts`, boolean filters | filtering the wrong column |
| 4 | P | py | Rows or numbers? | cdr_provider_a | `len` vs `nunique` | rows vs entities |
| 5 | B | sql | Who talks to whom most | cdr_provider_a | `GROUP BY`, `COUNT`, `HAVING`, `LIMIT` | `WHERE` instead of `HAVING` |
| 6 | B | py | Busy days | cdr_provider_a | `groupby`, `agg`, `idxmax` | grouping by timestamp instead of date |
| 7 | B | sql | Where the boxes come from | manifests | `GROUP BY` on two columns, `HAVING` | counting bills instead of containers |
| 8 | F | py | The filter that forgot itself | manifests | chained filters | second filter applied to the original frame |
| 9 | B | py | Camera traffic by the hour | anpr_reads | `dt.hour`, `groupby` on two keys, `unstack` | wrong aggregation level |
| 10 | T | sql | From pandas to SQL: camera traffic | anpr_reads | translate a `groupby` | `COUNT(*)` vs `COUNT(DISTINCT)` |
| 11 | B | sql | Weight classes | manifests | `CASE WHEN`, ranges | overlapping or open-ended ranges |
| 12 | B | py | Who is behind a number? | subscriptions | `isna`, `mean` of a boolean, `groupby` | `NaN` silently ignored |
| 13 | F | sql | Busy machines | terminal_events | `COUNT(DISTINCT)` | counting events instead of containers |
| 14 | P | py | Where did the missing ones go? | subscriptions | `groupby` and `NaN` keys | `groupby` drops `NaN` by default |
| 15 | W | – | Describe a dataset | cdr_provider_a | writing about coverage and limits | claiming more than the data shows |

## Phase II: Real exports (weeks 4–6)

Getting messy deliveries into shape.

| # | Type | Lang | Title | Data | Skills | Typical error tested |
| --- | --- | --- | --- | --- | --- | --- |
| 16 | B | py | Night owls | cdr_provider_a | `to_datetime`, `dt.hour`, conditions across midnight | night defined as `hour > 22 and hour < 6` |
| 17 | B | py | A provider that lives in UTC | cdr_provider_b | `sep=";"`, UTC parsing, `tz_convert` | treating UTC as local time |
| 18 | F | py | One hour off | cdr_provider_b | `tz_localize` vs `tz_convert` | localising UTC strings as Amsterdam |
| 19 | B | py | The night the clock changed | anpr_reads | aware timestamps, elapsed time over the DST switch | subtracting naive local times |
| 20 | B | sql | Weekdays in SQLite | cdr_provider_a | `strftime`, `CAST` | `%w` starts on Sunday |
| 21 | B | py | SQL from Python | manifests | `sqlite3`, `to_sql`, `read_sql_query` | sorting outside the query |
| 22 | B | py | One number, five spellings | cdr_provider_b | string methods, a normalising function | forgetting a notation |
| 23 | B | py | An Excel file with a title page | cdr_provider_c | `read_excel`, `skiprows`, footer rows, `dtype=str` | the footer read as data; leading zero lost |
| 24 | B | py | Three providers, one table | cdr_provider_a/b/c | harmonising schemas, `concat` | direction flipped; time zones mixed |
| 25 | F | py | Counted twice | cdr_provider_b | `duplicated`, `drop_duplicates` | overlapping deliveries |
| 26 | B | py | Plates typed by hand | gate_transactions, vehicle_register | normalising keys before a join | spaces and case |
| 27 | B | py | Check digits I: containers | manifests | ISO 6346, functions, `apply` | letter values skip multiples of 11 |
| 28 | B | py | Check digits II: handsets | handset_history | Luhn algorithm | doubling the wrong digits |
| 29 | B | py | Dutch amounts | bank_b_transactions | `str.replace`, signs from `Af/Bij` | `1.234,56` read as 1.234 |
| 30 | B | py | The planner's workbook | roster_planned.xlsx | `sheet_name=None`, `melt`, `concat` | header rows; wide vs long |
| 31 | F | py | The banana that vanished | manifests | `dtype`, `zfill` | leading zeros lost from codes |

## Phase III: Linking (weeks 7–9)

Joins and their traps.

| # | Type | Lang | Title | Data | Skills | Typical error tested |
| --- | --- | --- | --- | --- | --- | --- |
| 32 | B | py | Putting names to numbers | cdr_provider_a, subscriptions, persons | `merge`, `how=`, `validate=` | — |
| 33 | F | py | More calls than there were | cdr_provider_a, subscriptions | many-to-one checks | duplicate keys multiply rows |
| 34 | B | sql | Boxes that never left | terminal_events | `LEFT JOIN ... IS NULL`, `NOT EXISTS` | `NOT IN` with `NULL` |
| 35 | F | sql | The left join that wasn't | manifests, gate_transactions | conditions in `ON` vs `WHERE` | filter in `WHERE` turns a left join into an inner join |
| 36 | P | py | How many rows after the merge? | small frames | merge cardinality | many-to-many |
| 37 | B | py | Who is not on the list? | roster_changes, staff_register | anti-join with `indicator=True` | — |
| 38 | B | py | The subscriber at the time | cdr_provider_a, subscriptions | range join in pandas | ignoring validity periods |
| 39 | B | sql | The subscriber at the time, in SQL | cdr_provider_a, subscriptions | `BETWEEN`, open end dates | `NULL` end dates |
| 40 | B | py | A query with parameters | cdr_provider_a | functions around SQL, `?` parameters | values pasted into the query text |
| 41 | B | py | Many ways to write a company | manifests, company_register | normalising names, matching | over-matching on short words |
| 42 | B | py | The renter at the desk | vehicle_rentals, persons | name and date-of-birth matching | date formats |
| 43 | B | py | Phones that changed SIM | handset_history | grouping on IMEI, chains | — |
| 44 | B | py | Night shifts on arrival days | roster_changes, vessel_calls | joins on dates, `requested_at` vs `date` | — |
| 45 | F | py | The shift that crossed midnight | badge_access, staff_register | assigning events to shifts | night shift counted on the wrong day |
| 46 | T | sql | Arrival days in SQL | roster_changes, vessel_calls | translate 42 | — |
| 47 | W | – | What the roster shows | — | writing a careful finding | base rates and red herrings |

## Phase IV: Time and place (weeks 10–12)

| # | Type | Lang | Title | Data | Skills | Typical error tested |
| --- | --- | --- | --- | --- | --- | --- |
| 48 | B | py | How far is it? | anpr_cameras | vectorised haversine | — |
| 49 | F | py | A very small planet | cell_sites | radians | degrees in trigonometry |
| 50 | B | py | Which antennas could see the fence? | cell_sites | radius, bearing, beam width | angles that wrap around 360 |
| 51 | B | py | Inside the fence | gps_tracker | geofencing with a polygon | — |
| 52 | B | py | Drawing a track | gps_tracker | matplotlib, UTC to local | — |
| 53 | B | py | Impossible speeds | gps_tracker | `diff`, speed between points, duplicates | — |
| 54 | B | py | Where did it stop? | gps_tracker | stop detection, run-length grouping | — |
| 55 | B | py | Silence on the line | gps_tracker | gaps, battery | — |
| 56 | B | py | A tracker in the wrong place | gps_tracker, tracker_installations | interval checks | trusting the log |
| 57 | B | sql | Time between sightings | anpr_reads | window functions, `LAG` | `PARTITION BY` missing |
| 58 | B | py | A camera that runs fast | anpr_reads | travel time distributions per week | — |
| 59 | B | py | Driving together | anpr_reads | self-join in a time window, counting nights | counting reads instead of cameras |
| 60 | B | py | Misread plates | anpr_reads, vehicle_register | fuzzy matching with a confusion map | — |
| 61 | B | py | A container's life | terminal_events | timelines, `logged_at` vs `timestamp`, dwell time | sorting on the wrong time |
| 62 | B | py | Moves without an order | forklift_telematics, warehouse_tasks | matching events to tasks in time windows | — |

## Phase V: Networks, money and text (weeks 13–15)

| # | Type | Lang | Title | Data | Skills | Typical error tested |
| --- | --- | --- | --- | --- | --- | --- |
| 63 | B | py | Who talks to whom | harmonised CDR | edge lists, `networkx`, degree | direction and duplicates |
| 64 | B | py | Friends in common | harmonised CDR | set operations | — |
| 65 | B | py | The bridge | harmonised CDR | shortest paths, betweenness | — |
| 66 | B | py | Same person, new number? | cdr_provider_b | contact overlap (Jaccard) | — |
| 67 | B | py | Two phones, one pocket | cdr_provider_a, cdr_provider_b | co-location in time windows | time zones again |
| 68 | B | py | Boards and addresses | company_register, company_officers | bipartite networks | a shared address is not a link |
| 69 | B | sql | Just under the line | bank_a_transactions | structuring in SQL | — |
| 70 | B | py | In and out | bank_a_transactions | flow-through ratios per account | — |
| 71 | F | py | Money counted twice | bank_a, bank_b | dedupe across sources | the same transaction in two banks |
| 72 | B | py | Two hops | bank_a, bank_b | following money | cycles |
| 73 | B | py | Reading a chat export | device_01_kwik | regex line parsing, multi-chat files | — |
| 74 | B | py | Reading JSON | device_02_relay | `json`, `json_normalize`, epoch ms | ms vs s |
| 75 | B | py | Numbers in the text | device_01, device_02 | regex extraction | container numbers with spaces |
| 76 | B | py | Words out of place | device_01 | word frequencies, log ratios | — |
| 77 | B | py | The phone with the wrong clock | device_03, cdr_provider_a | estimating a clock offset | — |

## Phase VI: Casework (weeks 16–18)

| # | Type | Lang | Title | Data | Skills |
| --- | --- | --- | --- | --- | --- |
| 78 | B | py | From notebook to functions | cdr_provider_b | functions, docstrings, reuse |
| 79 | F | py | A colleague's script | several | code review: three bugs |
| 80 | B | sql | Readable SQL | terminal_events, manifests | CTEs |
| 81 | B | py | Case A, day 1: what do we have? | several | inventory of sources and time zones |
| 82 | B | py | Case A, day 2: one timeline | several | merging sources into one timeline |
| 83 | B | py | Case A, day 3: who was there? | several | identifying vehicles, phones, badges |
| 84 | W | – | Case A, day 4: the finding | — | written finding |
| 85 | B | py | Case B, day 1: the company | register, officers, accounts | company profile |
| 86 | B | py | Case B, day 2: boxes and cash | manifests, bank_a | linking arrivals and money |
| 87 | W | – | Case B, day 3: the finding | — | written finding |
| 88 | B | py | Case C, day 1: one person, four numbers | subscriptions, handsets, CDR | the phone chain |
| 89 | B | py | Case C, day 2: names | several | from identifiers to people |
| 90 | B | py | Case C, day 3: a reusable timeline | several | a function a colleague can run |
| 91 | W | – | Case C, day 4: the report | — | written report |
| 92 | P | py | Last review: one number, eight traps | — | eight silent mistakes in one script |
