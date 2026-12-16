---
id: 30
title: The planner's workbook
type: build
lang: python
week: 6
phase: 2
data: [roster_planned.xlsx]
skills: [sheet_name=None, melt, concat, ISO weeks]
minutes: 40
---
## New

`df.rename(columns={"Old name": "new_name"})` renames columns: useful for exports with spaces, capitals or Dutch names in the headers. Combined with `read_excel(..., header=...)` and `skiprows`, it turns a planner's sheet into a normal table.

## Task

The planned roster comes as the planners keep it: one sheet per week, a title and a legend above the table, Dutch column headers, and one column per day (`ma 29-12`, `di 30-12`, ...). That layout is easy to read and hard to analyse. Turn it into a **long** table.

Define `roster`: a DataFrame with one row per person per day and the columns:

- `staff_id` (from `Personeelsnr`);
- `date`: text, `yyyy-mm-dd`;
- `code`: the roster code as in the sheet (`V`, `L`, `N`, `K`, `VL`, `ZK`, `-`).

Then define `code_counts`: a DataFrame with columns `code` and `n`, counting the codes over the whole workbook, sorted by `code`.

The sheets are ISO weeks of 2026. Week 1 starts on Monday 29 December **2025**.

## Starter

```python
import pandas as pd

sheets = pd.read_excel("data/roster_planned.xlsx", sheet_name=None, header=None)
print(list(sheets))
print(sheets["Week 01"].head(6))

roster = ...
code_counts = ...
```

## Solution

```python
from datetime import date

import pandas as pd

sheets = pd.read_excel("data/roster_planned.xlsx", sheet_name=None, skiprows=3, dtype=str)

parts = []
for name, sheet in sheets.items():
    week = int(name.split()[-1])
    day_cols = list(sheet.columns[4:])          # 'ma 29-12', 'di 30-12', ...
    long = sheet.melt(id_vars=["Personeelsnr"], value_vars=day_cols, var_name="col", value_name="code")
    position = long["col"].map({c: i + 1 for i, c in enumerate(day_cols)})   # Monday = 1
    long["date"] = [date.fromisocalendar(2026, week, d).isoformat() for d in position]
    parts.append(long.rename(columns={"Personeelsnr": "staff_id"})[["staff_id", "date", "code"]])

roster = pd.concat(parts, ignore_index=True)
code_counts = roster.groupby("code").size().reset_index(name="n")
print(len(roster))
print(code_counts)
```

## Check

```python
c.frame("roster", cols=["staff_id", "date", "code"], rows_msg="Did you read every sheet, and skip the lines above the table?")
c.frame("code_counts")
```

## Wrong: only the first sheet

```python
from datetime import date
import pandas as pd
sheet = pd.read_excel("data/roster_planned.xlsx", skiprows=3, dtype=str)
cols = list(sheet.columns[4:])
long = sheet.melt(id_vars=["Personeelsnr"], value_vars=cols, var_name="col", value_name="code")
long["date"] = [date.fromisocalendar(2026, 1, cols.index(c) + 1).isoformat() for c in long["col"]]
roster = long.rename(columns={"Personeelsnr": "staff_id"})[["staff_id", "date", "code"]]
code_counts = roster.groupby("code").size().reset_index(name="n")
```

## Wrong: every date in 2026

```python
import pandas as pd
sheets = pd.read_excel("data/roster_planned.xlsx", sheet_name=None, skiprows=3, dtype=str)
parts = []
for name, sheet in sheets.items():
    cols = list(sheet.columns[4:])
    long = sheet.melt(id_vars=["Personeelsnr"], value_vars=cols, var_name="col", value_name="code")
    long["date"] = pd.to_datetime(long["col"].str[3:] + "-2026", format="%d-%m-%Y").dt.strftime("%Y-%m-%d")
    parts.append(long.rename(columns={"Personeelsnr": "staff_id"})[["staff_id", "date", "code"]])
roster = pd.concat(parts, ignore_index=True)
code_counts = roster.groupby("code").size().reset_index(name="n")
```

## Hints

1. `sheet_name=None` returns a dictionary of all sheets: `{name: DataFrame}`. Loop over `.items()`.
2. `skiprows=3` puts the header row in place. `melt` turns the seven day columns into rows: `sheet.melt(id_vars=["Personeelsnr"], value_vars=day_cols, var_name="col", value_name="code")`.
3. The column header has no year. Use the week number from the sheet name and the position of the day: `date.fromisocalendar(2026, week, weekday)` with Monday = 1.

## Explanation

*Wide* tables (one column per day) suit people; *long* tables (one row per observation) suit analysis. Almost everything later on, such as comparing planned with actual shifts or joining badge swipes onto shifts, needs the long form. `melt` is the step between the two, and `pivot` is the way back.

Dates without a year are a trap at the turn of the year. `29-12` in week 1 belongs to 2025. The second wrong answer puts those three days in December 2026, eleven months after the facts. Derive the date from information that is unambiguous, such as the ISO week and the weekday, and check the first and last dates of your result.
