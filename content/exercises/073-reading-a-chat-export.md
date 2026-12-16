---
id: 73
title: Reading a chat export
type: build
lang: python
week: 15
phase: 5
data: [messages/device_01_kwik.txt]
skills: [parsing text files, regular expressions, multi-line records, day-first dates]
minutes: 35
---
## New

Reading a file line by line:

```python
with open("data/messages/device_01_kwik.txt", encoding="utf-8") as f:
    lines = f.read().splitlines()
```

`with` closes the file when the block ends. Chat exports are text, not tables: you read the lines, recognise the start of each message with a regular expression, and attach the lines that do not match to the message before.

## Task

Phones come back from a forensic examination with the messaging apps exported. The app *Kwik* exports plain text: a header per chat, then one message per line, in this form:

```
===== Chat: Bolle =====
[02-04-2026, 12:04:25] Ik: wat eten we
```

`Ik` is the phone's owner. Read `data/messages/device_01_kwik.txt` (open it in the data panel first) and define:

1. `msgs`: one row per message, in the order of the file, with columns `chat`, `time` (a datetime), `sender` and `text`. Some messages run over **several lines**: the extra lines have no `[date]` in front. Keep them as part of the message, joined with `"\n"`.
2. `per_chat`: per chat the number of messages (`n_messages`) and the first and last date (`first`, `last`, text `yyyy-mm-dd`), sorted by `n_messages` from high to low, then `chat`.
3. `n_media`: the number of messages with text `<Media weggelaten>` (a photo or video that was not exported), and `n_deleted`: the number with text `Dit bericht is verwijderd`.

## Starter

```python
import re

import pandas as pd

with open("data/messages/device_01_kwik.txt", encoding="utf-8") as f:
    lines = f.read().splitlines()
print(lines[:5])

msgs = ...
per_chat = ...
n_media = ...
n_deleted = ...
```

## Solution

```python
import re

import pandas as pd

with open("data/messages/device_01_kwik.txt", encoding="utf-8") as f:
    lines = f.read().splitlines()

LINE = re.compile(r"^\[(\d{2}-\d{2}-\d{4}), (\d{2}:\d{2}:\d{2})\] ([^:]+): (.*)$")
HEAD = re.compile(r"^===== Chat: (.*) =====$")

rows = []
chat = None
for line in lines:
    h = HEAD.match(line)
    m = LINE.match(line)
    if h:
        chat = h.group(1)
    elif m:
        rows.append([chat, m.group(1) + " " + m.group(2), m.group(3), m.group(4)])
    elif line and rows:
        rows[-1][3] += "\n" + line          # a continuation line belongs to the previous message

msgs = pd.DataFrame(rows, columns=["chat", "time", "sender", "text"])
msgs["time"] = pd.to_datetime(msgs["time"], format="%d-%m-%Y %H:%M:%S")

per_chat = (msgs.assign(day=msgs["time"].dt.strftime("%Y-%m-%d"))
                .groupby("chat").agg(n_messages=("text", "size"), first=("day", "min"), last=("day", "max"))
                .reset_index()
                .sort_values(["n_messages", "chat"], ascending=[False, True]).reset_index(drop=True))
n_media = int((msgs["text"] == "<Media weggelaten>").sum())
n_deleted = int((msgs["text"] == "Dit bericht is verwijderd").sum())
print(msgs[msgs["text"].str.contains("\n")])
print(per_chat)
```

## Check

```python
c.frame("msgs", order=True, rows_msg="One row per message; lines without a [date] belong to the message above.")
c.frame("per_chat", order=True)
c.value("n_media")
c.value("n_deleted")
```

## Wrong: extra lines dropped

```python
import re
import pandas as pd
with open("data/messages/device_01_kwik.txt", encoding="utf-8") as f:
    lines = f.read().splitlines()
rows, chat = [], None
for line in lines:
    h = re.match(r"^===== Chat: (.*) =====$", line)
    m = re.match(r"^\[(\d{2}-\d{2}-\d{4}), (\d{2}:\d{2}:\d{2})\] ([^:]+): (.*)$", line)
    if h:
        chat = h.group(1)
    elif m:
        rows.append([chat, m.group(1) + " " + m.group(2), m.group(3), m.group(4)])
msgs = pd.DataFrame(rows, columns=["chat", "time", "sender", "text"])
msgs["time"] = pd.to_datetime(msgs["time"], format="%d-%m-%Y %H:%M:%S")
per_chat = msgs.assign(day=msgs["time"].dt.strftime("%Y-%m-%d")).groupby("chat").agg(n_messages=("text", "size"), first=("day", "min"), last=("day", "max")).reset_index().sort_values(["n_messages", "chat"], ascending=[False, True]).reset_index(drop=True)
n_media = int((msgs["text"] == "<Media weggelaten>").sum())
n_deleted = int((msgs["text"] == "Dit bericht is verwijderd").sum())
```

## Wrong: month read first

```python
import re
import pandas as pd
with open("data/messages/device_01_kwik.txt", encoding="utf-8") as f:
    lines = f.read().splitlines()
rows, chat = [], None
for line in lines:
    h = re.match(r"^===== Chat: (.*) =====$", line)
    m = re.match(r"^\[(\d{2}-\d{2}-\d{4}), (\d{2}:\d{2}:\d{2})\] ([^:]+): (.*)$", line)
    if h:
        chat = h.group(1)
    elif m:
        rows.append([chat, m.group(1) + " " + m.group(2), m.group(3), m.group(4)])
    elif line and rows:
        rows[-1][3] += "\n" + line
msgs = pd.DataFrame(rows, columns=["chat", "time", "sender", "text"])
msgs["time"] = pd.to_datetime(msgs["time"], format="%m-%d-%Y %H:%M:%S", errors="coerce")
per_chat = msgs.assign(day=msgs["time"].dt.strftime("%Y-%m-%d")).groupby("chat").agg(n_messages=("text", "size"), first=("day", "min"), last=("day", "max")).reset_index().sort_values(["n_messages", "chat"], ascending=[False, True]).reset_index(drop=True)
n_media = int((msgs["text"] == "<Media weggelaten>").sum())
n_deleted = int((msgs["text"] == "Dit bericht is verwijderd").sum())
```

## Hints

1. Loop over the lines and keep track of the current chat. Three kinds of line: a header, a message, and anything else.
2. A regular expression with groups takes a message line apart: `^\[(\d{2}-\d{2}-\d{4}), (\d{2}:\d{2}:\d{2})\] ([^:]+): (.*)$`. The sender is "everything up to the first colon", which is why `[^:]+` works.
3. A non-empty line that is neither header nor message is a continuation: add it to the text of the last message.
4. The dates are day first. Give `pd.to_datetime` the exact `format`.

## Explanation

Parsing a text export is a small state machine: you read line by line and remember where you are (which chat, which message). Multi-line messages are the classic trap: a naive parser either drops the extra lines, or worse, treats them as broken messages and loses the sender.

The second trap is the date. `02-04-2026` is 2 April in a Dutch export and 4 February in an American one. pandas guesses month first unless told otherwise; with `errors="coerce"` every date after the 12th silently becomes empty. Always give the format when you know it.

From the next exercises on, `read_kwik` in the `casebook` helper module does exactly this, so you can start from a table.
