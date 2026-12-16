---
id: 32
title: Putting names to numbers
type: build
lang: python
week: 7
phase: 3
data: [cdr_provider_a.csv, subscriptions.csv, persons.csv]
skills: [merge, how=, validate=]
minutes: 30
---
## New

**Joining tables** in pandas is `merge`: rows of two tables are put side by side where the key columns match.

```python
reads.merge(cams, on="camera_id", how="left", validate="many_to_one")
```

- `how="left"` keeps every row of the left table, also without a match (the right columns are then empty); `how="inner"` keeps only matches.
- `validate="many_to_one"` makes pandas stop with an error if the right table has the same key twice. Without it, a duplicate key silently doubles rows. Use it every time.

See the reference note on joins.

## Task

Phase III is about linking tables. Linking is where most silent errors in analysis are made, so every exercise in this phase asks you to check what a join did.

For target `+31609876972`, make a contact list with names. Define `contacts`: one row per **other number** the target was in contact with (voice and sms, not data), with the columns:

- `other`: the other number;
- `n`: the number of events with that number;
- `owner_person_id`, `first_name`, `last_name`: the current registered owner, empty if there is none (prepaid without registration).

Use only subscriptions that are still running (no `end_date`). Sort by `n` from high to low, then by `other`. Use `validate=` in your merges, so that pandas stops you if a key is not unique.

## Starter

```python
import pandas as pd

cdr = pd.read_csv("data/cdr_provider_a.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)
persons = pd.read_csv("data/persons.csv", dtype=str)

contacts = ...
```

## Solution

```python
import pandas as pd

cdr = pd.read_csv("data/cdr_provider_a.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)
persons = pd.read_csv("data/persons.csv", dtype=str)

mine = cdr[(cdr["target"] == "+31609876972") & (cdr["event_type"] != "data")].copy()
mine["other"] = mine["b_number"].where(mine["a_number"] == mine["target"], mine["a_number"])
counts = mine.groupby("other").size().reset_index(name="n")

current = subs[subs["end_date"].isna()][["msisdn", "owner_person_id"]]
contacts = (counts.merge(current, left_on="other", right_on="msisdn", how="left", validate="one_to_one")
                  .merge(persons[["person_id", "first_name", "last_name"]],
                         left_on="owner_person_id", right_on="person_id", how="left", validate="many_to_one"))
contacts = (contacts[["other", "n", "owner_person_id", "first_name", "last_name"]]
            .sort_values(["n", "other"], ascending=[False, True]))
print(len(counts), len(contacts))
print(contacts.head(10))
```

## Check

```python
c.frame("contacts", cols=["other", "n", "owner_person_id", "first_name", "last_name"], order=True,
        rows_msg="One row per other number: did a merge drop or multiply rows?")
```

## Wrong: inner join drops the unregistered

```python
import pandas as pd
cdr = pd.read_csv("data/cdr_provider_a.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)
persons = pd.read_csv("data/persons.csv", dtype=str)
mine = cdr[(cdr["target"] == "+31609876972") & (cdr["event_type"] != "data")].copy()
mine["other"] = mine["b_number"].where(mine["a_number"] == mine["target"], mine["a_number"])
counts = mine.groupby("other").size().reset_index(name="n")
cur = subs[subs["end_date"].isna()]
contacts = counts.merge(cur, left_on="other", right_on="msisdn").merge(persons, left_on="owner_person_id", right_on="person_id")
contacts = contacts[["other", "n", "owner_person_id", "first_name", "last_name"]].sort_values(["n", "other"], ascending=[False, True])
```

## Wrong: other party taken from one column

```python
import pandas as pd
cdr = pd.read_csv("data/cdr_provider_a.csv", dtype=str)
subs = pd.read_csv("data/subscriptions.csv", dtype=str)
persons = pd.read_csv("data/persons.csv", dtype=str)
mine = cdr[(cdr["target"] == "+31609876972") & (cdr["event_type"] != "data")].copy()
mine["other"] = mine["b_number"]
counts = mine.groupby("other").size().reset_index(name="n")
cur = subs[subs["end_date"].isna()]
contacts = counts.merge(cur, left_on="other", right_on="msisdn", how="left").merge(persons, left_on="owner_person_id", right_on="person_id", how="left")
contacts = contacts[["other", "n", "owner_person_id", "first_name", "last_name"]].sort_values(["n", "other"], ascending=[False, True])
```

## Hints

1. Work out the other party first: the `b_number` when the target is the `a_number`, otherwise the `a_number`. Count per other number.
2. `how="left"` keeps every contact, also those without a registered owner. The owner columns are then empty.
3. `validate="one_to_one"` (contacts to current subscriptions) and `validate="many_to_one"` (to persons) make pandas raise an error if a key on the right appears twice. Try the merge with *all* subscriptions to see what happens.

## Explanation

`merge` defaults to an inner join, which keeps only rows that match on both sides. For a contact list that is a quiet disaster: the unregistered prepaid numbers, often the most interesting ones, simply disappear.

`validate=` is cheap insurance. If you assume that each number has one subscription and it does not, the merge multiplies rows without a word. With `validate`, the assumption becomes a test that fails loudly. Try it with all subscriptions instead of the current ones: some numbers have more than one row. Why that is, is the subject of the next exercises.

"Current owner" is also a choice. The events go back to January; a number can change hands. "The subscriber at the time" does this properly.
