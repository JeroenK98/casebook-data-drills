---
id: 74
title: Words out of place
type: build
lang: python
week: 15
phase: 5
data: [messages]
skills: [tokenising, word frequencies, smoothed log ratios, keyword in context]
minutes: 35
---
## Task

People who discuss things they should not, use ordinary words with a special meaning. A first way to find such words: compare word frequencies in the **operational** chats (with the people under investigation) with those in all other chats.

The setup loads all messages into `msgs` and lists the operational chats as `(device, chat)` pairs in `OPS`. Leave out messages with the text `<Media weggelaten>` or `Dit bericht is verwijderd`.

1. Define `tokens`: one row per word with columns `ops` (True for words from operational chats) and `word`: lower case, letters only (no digits, no punctuation, no emoji). Use the pattern `[^\W\d_]+`.
2. Define `freq`: per word, the counts `ops_n` and `rest_n`, and the **smoothed log ratio**

   `log_ratio = log2( ((ops_n + 1) / (OPS_TOTAL + V)) / ((rest_n + 1) / (REST_TOTAL + V)) )`

   where `OPS_TOTAL` and `REST_TOTAL` are the total number of words in each group and `V` the number of different words overall. Keep words with `ops_n` of at least 3; round `log_ratio` to 3 decimals; sort by `log_ratio` from high to low, then `word`.
3. Define `shared`: the five words in `freq` with the highest `log_ratio` that also occur **at least 5 times** in the other chats (sorted list in that order).
4. Define `kwic` (*keyword in context*): every message, from any chat, that contains the word `kantoor`, with columns `device`, `chat`, `time`, `text`, sorted by `time`.

## Setup

```python
from casebook import load_messages

msgs = load_messages()
OPS = [("device_01", "Bolle"), ("device_01", "Emma haven"), ("device_01", "W J."), ("device_01", "Tante"),
       ("device_02", "Baas"), ("device_03", "Tomasz"), ("device_04", "R")]
```

## Starter

```python
import numpy as np
import pandas as pd

tokens = ...
freq = ...
shared = ...
kwic = ...
```

## Solution

```python
import numpy as np
import pandas as pd

m = msgs[~msgs["text"].isin(["<Media weggelaten>", "Dit bericht is verwijderd"])].copy()
m["ops"] = [(d, c) in set(OPS) for d, c in zip(m["device"], m["chat"])]
m["word"] = m["text"].str.lower().str.findall(r"[^\W\d_]+")
tokens = m[["ops", "word"]].explode("word").dropna(subset=["word"]).reset_index(drop=True)

counts = pd.crosstab(tokens["word"], tokens["ops"]).rename(columns={True: "ops_n", False: "rest_n"})
V = len(counts)
OPS_TOTAL, REST_TOTAL = counts["ops_n"].sum(), counts["rest_n"].sum()
counts["log_ratio"] = np.log2(((counts["ops_n"] + 1) / (OPS_TOTAL + V)) / ((counts["rest_n"] + 1) / (REST_TOTAL + V))).round(3)
freq = (counts[counts["ops_n"] >= 3].reset_index()[["word", "ops_n", "rest_n", "log_ratio"]]
          .sort_values(["log_ratio", "word"], ascending=[False, True]).reset_index(drop=True))

shared = freq.loc[freq["rest_n"] >= 5, "word"].head(5).tolist()

kwic = (msgs[msgs["text"].str.lower().str.contains(r"\bkantoor\b")]
            [["device", "chat", "time", "text"]].sort_values("time").reset_index(drop=True))
print(freq.head(15))
print(shared)
print(kwic)
```

## Check

```python
c.ok(len(U.get("tokens", [])) == len(S["tokens"]), "`tokens` has the right number of words.",
     f"`tokens` should have {len(S['tokens'])} rows, one per word; it has {len(U.get('tokens', []))}.", "rows")
c.frame("freq", order=True, tol=1e-3)
c.collection("shared", ordered=True)
c.frame("kwic", order=True)
```

## Wrong: raw counts compared

```python
import numpy as np
import pandas as pd
m = msgs[~msgs["text"].isin(["<Media weggelaten>", "Dit bericht is verwijderd"])].copy()
m["ops"] = [(d, c) in set(OPS) for d, c in zip(m["device"], m["chat"])]
m["word"] = m["text"].str.lower().str.findall(r"[^\W\d_]+")
tokens = m[["ops", "word"]].explode("word").dropna(subset=["word"]).reset_index(drop=True)
counts = pd.crosstab(tokens["word"], tokens["ops"]).rename(columns={True: "ops_n", False: "rest_n"})
counts["log_ratio"] = np.log2((counts["ops_n"] + 1) / (counts["rest_n"] + 1)).round(3)
freq = counts[counts["ops_n"] >= 3].reset_index()[["word", "ops_n", "rest_n", "log_ratio"]].sort_values(["log_ratio", "word"], ascending=[False, True]).reset_index(drop=True)
shared = freq.loc[freq["rest_n"] >= 5, "word"].head(5).tolist()
kwic = msgs[msgs["text"].str.lower().str.contains(r"\bkantoor\b")][["device", "chat", "time", "text"]].sort_values("time").reset_index(drop=True)
```

## Wrong: digits and emoji counted as words

```python
import numpy as np
import pandas as pd
m = msgs[~msgs["text"].isin(["<Media weggelaten>", "Dit bericht is verwijderd"])].copy()
m["ops"] = [(d, c) in set(OPS) for d, c in zip(m["device"], m["chat"])]
m["word"] = m["text"].str.lower().str.split()
tokens = m[["ops", "word"]].explode("word").dropna(subset=["word"]).reset_index(drop=True)
counts = pd.crosstab(tokens["word"], tokens["ops"]).rename(columns={True: "ops_n", False: "rest_n"})
V = len(counts)
o, r = counts["ops_n"].sum(), counts["rest_n"].sum()
counts["log_ratio"] = np.log2(((counts["ops_n"] + 1) / (o + V)) / ((counts["rest_n"] + 1) / (r + V))).round(3)
freq = counts[counts["ops_n"] >= 3].reset_index()[["word", "ops_n", "rest_n", "log_ratio"]].sort_values(["log_ratio", "word"], ascending=[False, True]).reset_index(drop=True)
shared = freq.loc[freq["rest_n"] >= 5, "word"].head(5).tolist()
kwic = msgs[msgs["text"].str.lower().str.contains(r"\bkantoor\b")][["device", "chat", "time", "text"]].sort_values("time").reset_index(drop=True)
```

## Hints

1. `str.findall(r"[^\W\d_]+")` gives the words per message: "a word character that is not a digit or an underscore", which includes letters like é.
2. `pd.crosstab(tokens["word"], tokens["ops"])` counts each word in both groups at once.
3. Adding 1 to every count (*smoothing*) keeps a word that never occurs in one group from giving a division by zero.
4. For `kwic`, use `\bkantoor\b` so that words that merely contain "kantoor" do not match.

## Explanation

The top of `freq` is dominated by words that occur *only* in the operational chats: a sign of how repetitive those conversations are. More interesting are the words that also occur elsewhere, but much more often here. `nacht` belongs to the night shifts that are swapped at short notice; `hem`, `toch` and `op` are small words that say nothing on their own and show that a ranking always needs a reader. `kantoor` is the one to read in context: "koffie ligt klaar, op kantoor" in one chat, and "ben ff naar kantoor" on Tuesday evenings in a group chat of someone who has no office job. Combined with the trackers, "kantoor" points to the storage unit.

Your background in text analysis applies directly here: frequency comparison finds candidates, reading in context decides. The log ratio is one of the simplest keyness measures; corpus linguistics has better ones (log-likelihood, for instance), but for a first ranking it is enough. Never present a keyword list without the passages behind it.
