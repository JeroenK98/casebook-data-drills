---
id: 74
title: Relay in JSON
type: build
lang: python
week: 15
phase: 5
data: [messages/device_04_relay.json]
skills: [nested JSON, epoch milliseconds, time zones, complete hour ranges]
minutes: 30
---
## New

JSON is nested data: dictionaries (`{}`) and lists (`[]`) inside each other. `json.load(f)` turns a file into those Python objects; `pd.json_normalize(list_of_dicts)` flattens a list of them into a table.

```python
import json
with open(path, encoding="utf-8") as f:
    data = json.load(f)
print(data.keys())       # look at the top level first
```

## Task

The app *Relay* exports JSON: a block `export` with metadata, a list `chats`, and a list `messages`. Each message has a `chat_id`, a `sender` (`owner` is the phone's owner), a `timestamp_ms` (milliseconds since 1 January 1970, **UTC**), a `type` and a `body`. Forwarded messages have an extra field `forwarded: true`; other messages lack the field altogether.

From `data/messages/device_04_relay.json`, define:

1. `owner`: the owner's number from the `export` block.
2. `msgs`: one row per message, sorted by `id`, with columns `id`, `chat` (the chat's title), `sender`, `time` (Dutch local time, without time zone), `type`, `body` and `forwarded` (True or False, never empty).
3. `by_hour`: the number of messages per local hour of the day, as a DataFrame with columns `hour` (0 to 23, **all 24 hours**, also those with no messages) and `n`.

## Starter

```python
import json

import pandas as pd

with open("data/messages/device_04_relay.json", encoding="utf-8") as f:
    js = json.load(f)
print(js.keys())
print(js["messages"][0])

owner = ...
msgs = ...
by_hour = ...
```

## Solution

```python
import json

import pandas as pd

with open("data/messages/device_04_relay.json", encoding="utf-8") as f:
    js = json.load(f)

owner = js["export"]["owner"]

chats = pd.DataFrame(js["chats"])[["chat_id", "title"]].rename(columns={"title": "chat"})
m = pd.DataFrame(js["messages"]).merge(chats, on="chat_id", how="left", validate="many_to_one")
m["time"] = (pd.to_datetime(m["timestamp_ms"], unit="ms", utc=True)
               .dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None))
m["forwarded"] = m["forwarded"].fillna(False).astype(bool) if "forwarded" in m else False
msgs = m[["id", "chat", "sender", "time", "type", "body", "forwarded"]].sort_values("id").reset_index(drop=True)

by_hour = (msgs["time"].dt.hour.value_counts()
               .reindex(range(24), fill_value=0)
               .rename_axis("hour").reset_index(name="n"))
print(owner)
print(msgs[msgs["forwarded"]])
print(by_hour.T)
```

## Check

```python
c.value("owner")
c.frame("msgs", order=True)
c.frame("by_hour", order=True, rows_msg="All 24 hours, also those without messages.")
```

## Wrong: UTC kept

```python
import json
import pandas as pd
with open("data/messages/device_04_relay.json", encoding="utf-8") as f:
    js = json.load(f)
owner = js["export"]["owner"]
chats = pd.DataFrame(js["chats"])[["chat_id", "title"]].rename(columns={"title": "chat"})
m = pd.DataFrame(js["messages"]).merge(chats, on="chat_id", how="left")
m["time"] = pd.to_datetime(m["timestamp_ms"], unit="ms")
m["forwarded"] = m["forwarded"].fillna(False).astype(bool)
msgs = m[["id", "chat", "sender", "time", "type", "body", "forwarded"]].sort_values("id").reset_index(drop=True)
by_hour = msgs["time"].dt.hour.value_counts().reindex(range(24), fill_value=0).rename_axis("hour").reset_index(name="n")
```

## Wrong: only the hours that occur

```python
import json
import pandas as pd
with open("data/messages/device_04_relay.json", encoding="utf-8") as f:
    js = json.load(f)
owner = js["export"]["owner"]
chats = pd.DataFrame(js["chats"])[["chat_id", "title"]].rename(columns={"title": "chat"})
m = pd.DataFrame(js["messages"]).merge(chats, on="chat_id", how="left")
m["time"] = pd.to_datetime(m["timestamp_ms"], unit="ms", utc=True).dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None)
m["forwarded"] = m["forwarded"].fillna(False).astype(bool)
msgs = m[["id", "chat", "sender", "time", "type", "body", "forwarded"]].sort_values("id").reset_index(drop=True)
by_hour = msgs.groupby(msgs["time"].dt.hour).size().rename_axis("hour").reset_index(name="n")
```

## Hints

1. `pd.DataFrame(js["messages"])` makes a table of the list; a field missing in some messages becomes `NaN` there.
2. `pd.to_datetime(..., unit="ms", utc=True)`, then `.dt.tz_convert("Europe/Amsterdam")`, then `.dt.tz_localize(None)` to drop the zone label.
3. `value_counts()` only lists hours that occur. `.reindex(range(24), fill_value=0)` adds the missing ones.

## Explanation

JSON exports are easier to parse than text, but they have their own traps. Times are often stored as epoch numbers in UTC; check whether they are seconds or milliseconds (a number of 13 digits is milliseconds) before converting. Optional fields are left out instead of set to false, so they arrive as `NaN`.

A count per hour should show the hours with nothing in them, too. A chart of activity by hour without the quiet hours looks continuous, and a reader will not notice that 3 a.m. is missing because nothing happened then, or because something did and it is in another export.
