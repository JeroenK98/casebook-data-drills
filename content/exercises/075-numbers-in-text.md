---
id: 75
title: Numbers in text
type: build
lang: python
week: 15
phase: 5
data: [messages, manifests.csv]
skills: [regex extraction, normalisation, partial identifiers]
minutes: 35
---
## New

`.str.findall(pattern)` gives, per row, a *list* of all matches. `.explode("col")` then gives each list element its own row (rows with an empty list get `NaN`):

```python
df["numbers"] = df["text"].str.findall(r"\+?31 ?6[\d ]{8,}")
df.explode("numbers")
```

## Task

People do not type identifiers the way databases store them. The setup loads all four phone exports into `msgs` (columns `device`, `chat`, `time`, `sender`, `text`).

1. Define `containers`: every **container number** written in a message, in whatever form: four letters, then six digits, then one check digit, in upper or lower case, possibly with spaces or a dash in between. Columns `device`, `chat`, `time`, `written` (exactly as typed) and `container` (normalised: 11 characters, upper case, no spaces or dashes), sorted by `time`.
2. Define `with_manifest`: `containers` merged with `manifests.csv` on the container number, columns `container`, `call_id`, `shipper`, `consignee`, `origin_country`, sorted by `container`.
3. One message gives only the **last five characters** of a second box, right after a full container number. Define `second_box`: the full container number from the same vessel call (`call_id`) whose number ends with those five characters.
4. Define `new_number`: the phone number announced in the messages as "nieuw nr", in international form `+316...`.

## Setup

```python
from casebook import load_messages

msgs = load_messages()
```

## Starter

```python
import re

import pandas as pd

man = pd.read_csv("data/manifests.csv", dtype=str)

containers = ...
with_manifest = ...
second_box = ...
new_number = ...
```

## Solution

```python
import re

import pandas as pd

man = pd.read_csv("data/manifests.csv", dtype=str)

PATTERN = r"\b([A-Za-z]{4}[\s-]?\d{6}\s?\d)\b"
found = msgs.assign(written=msgs["text"].str.findall(PATTERN)).explode("written").dropna(subset=["written"])
found["container"] = found["written"].str.replace(r"[\s-]", "", regex=True).str.upper()
containers = found[["device", "chat", "time", "written", "container"]].sort_values("time").reset_index(drop=True)

with_manifest = (containers[["container"]].drop_duplicates()
                 .merge(man[["container", "call_id", "shipper", "consignee", "origin_country"]],
                        on="container", how="left", validate="one_to_one")
                 .sort_values("container").reset_index(drop=True))

part = msgs[msgs["text"].str.fullmatch(r"en \d{5}")].iloc[0]
tail = part["text"][-5:]
before = containers[(containers["time"] < part["time"]) & (containers["chat"] == part["chat"])].iloc[-1]
call = man.loc[man["container"] == before["container"], "call_id"].iloc[0]
second_box = man.loc[(man["call_id"] == call) & man["container"].str.endswith(tail), "container"].iloc[0]

swap = msgs[msgs["text"].str.contains("nieuw nr")]["text"].iloc[0]
digits = re.sub(r"\D", "", re.search(r"nieuw nr ([\d ]+)", swap).group(1))
new_number = "+31" + digits.lstrip("0")
print(containers)
print(with_manifest)
print(second_box, new_number)
```

## Check

```python
c.frame("containers", order=True, rows_msg="Every container number in every form: spaces, a dash, lower case.")
c.frame("with_manifest", order=True)
c.value("second_box")
c.value("new_number")
```

## Wrong: upper case only

```python
import re
import pandas as pd
man = pd.read_csv("data/manifests.csv", dtype=str)
found = msgs.assign(written=msgs["text"].str.findall(r"\b([A-Z]{4}[\s-]?\d{6}\s?\d)\b")).explode("written").dropna(subset=["written"])
found["container"] = found["written"].str.replace(r"[\s-]", "", regex=True).str.upper()
containers = found[["device", "chat", "time", "written", "container"]].sort_values("time").reset_index(drop=True)
with_manifest = containers[["container"]].drop_duplicates().merge(man[["container", "call_id", "shipper", "consignee", "origin_country"]], on="container", how="left").sort_values("container").reset_index(drop=True)
second_box = "QVLU8905560"
new_number = "+31607844159"
```

## Wrong: any five digits at the end

```python
import re
import pandas as pd
man = pd.read_csv("data/manifests.csv", dtype=str)
found = msgs.assign(written=msgs["text"].str.findall(r"\b([A-Za-z]{4}[\s-]?\d{6}\s?\d)\b")).explode("written").dropna(subset=["written"])
found["container"] = found["written"].str.replace(r"[\s-]", "", regex=True).str.upper()
containers = found[["device", "chat", "time", "written", "container"]].sort_values("time").reset_index(drop=True)
with_manifest = containers[["container"]].drop_duplicates().merge(man[["container", "call_id", "shipper", "consignee", "origin_country"]], on="container", how="left").sort_values("container").reset_index(drop=True)
second_box = man.loc[man["container"].str.endswith("5560"), "container"].iloc[0]
new_number = "+316" + "07844159"
new_number = "0" + new_number[3:]
```

## Hints

1. `[A-Za-z]{4}` for the letters, `[\s-]?` for an optional space or dash. `str.findall` returns a list per message; `explode` gives one row per match.
2. Normalise with `str.replace(r"[\s-]", "", regex=True).str.upper()`.
3. For the partial number: find the message `en` + five digits, the last full container in the same chat before it, that container's `call_id`, and then the container in that call ending with the five digits.
4. For the phone number: keep the digits with `re.sub(r"\D", "", ...)` and put `+31` in front.

## Explanation

Three spellings of a container number occur in one chat, from the same sender. Database queries on exact strings would find one of them. The rule: write the pattern loosely, then normalise to one canonical form before you compare with anything.

The partial reference is typical of how people talk about things both sides already know. Five characters are not unique in a port with tens of thousands of containers, but within one vessel call they are. Narrow the search space with what the context tells you before matching on a fragment.

Note in `with_manifest` that the consignee is written three different ways for what is clearly one company. You met that problem in "Company names, cleaned".
