---
id: 23
title: An Excel file with a title page
type: build
lang: python
week: 5
phase: 2
data: [cdr_provider_c.xlsx]
skills: [read_excel, skiprows, dtype, date formats]
minutes: 25
---
## New

`pd.read_excel(path, sheet_name=..., skiprows=...)` reads a worksheet. Excel exports often start with a title page or a few header lines; open the file with `sheet_name=None` to get all sheets (a dictionary of sheet name → table) and look before choosing:

```python
sheets = pd.read_excel("data/some_file.xlsx", sheet_name=None)
print(list(sheets))                 # the sheet names
first = sheets["Sheet1"]
```

`sorted(values)` gives a sorted list of any collection of values.

## Task

Provider C delivers an Excel workbook made for people, not for programs: a title block on top, Dutch column names, dates as `dd-mm-yyyy`, and a closing line at the bottom. Open the [codebook](#/data/cdr_provider_c) and look at the preview of the first rows.

Load it into a clean DataFrame and define:

- `n_rows`: the number of real data rows;
- `n_targets`: the number of different requested numbers (`Doelnummer`);
- `first_event` and `last_event`: the earliest and latest moment in the data, as text `yyyy-mm-dd HH:MM:SS`;
- `targets`: the list of requested numbers in E.164 form (`+316...`).

The first load of this exercise installs the Excel reader, which takes a few seconds.

## Starter

```python
import pandas as pd

raw = pd.read_excel("data/cdr_provider_c.xlsx", header=None)
print(raw.head(8))
print(raw.tail(4))

n_rows = ...
n_targets = ...
first_event = ...
last_event = ...
targets = ...
```

## Solution

```python
import pandas as pd

c = pd.read_excel("data/cdr_provider_c.xlsx", skiprows=4, dtype=str)
c = c[c["Datum"].notna()].copy()           # drops the empty line and "Einde rapport"
c["start"] = pd.to_datetime(c["Datum"] + " " + c["Tijd"], format="%d-%m-%Y %H:%M:%S")

n_rows = len(c)
n_targets = c["Doelnummer"].nunique()
first_event = c["start"].min().strftime("%Y-%m-%d %H:%M:%S")
last_event = c["start"].max().strftime("%Y-%m-%d %H:%M:%S")
targets = sorted("+31" + t[1:] for t in c["Doelnummer"].unique())
print(n_rows, n_targets, first_event, last_event, targets)
```

## Check

```python
c.value("n_rows", msg="Skip the title block and drop the lines below the table.")
c.value("n_targets")
c.value("first_event", msg="Dates are day-month-year.")
c.value("last_event", msg="Dates are day-month-year.")
c.collection("targets")
```

## Wrong: the footer read as data

```python
import pandas as pd
c = pd.read_excel("data/cdr_provider_c.xlsx", skiprows=4, dtype=str)
n_rows = len(c)
n_targets = c["Doelnummer"].nunique()
ok = c[c["Datum"].notna()]
t = pd.to_datetime(ok["Datum"] + " " + ok["Tijd"], format="%d-%m-%Y %H:%M:%S")
first_event = t.min().strftime("%Y-%m-%d %H:%M:%S")
last_event = t.max().strftime("%Y-%m-%d %H:%M:%S")
targets = sorted("+31" + x[1:] for x in ok["Doelnummer"].unique())
```

## Wrong: month and day swapped

```python
import pandas as pd
c = pd.read_excel("data/cdr_provider_c.xlsx", skiprows=4, dtype=str)
c = c[c["Datum"].notna()]
t = pd.to_datetime(c["Datum"] + " " + c["Tijd"], format="%m-%d-%Y %H:%M:%S", errors="coerce")
n_rows = len(c)
n_targets = c["Doelnummer"].nunique()
first_event = t.min().strftime("%Y-%m-%d %H:%M:%S")
last_event = t.max().strftime("%Y-%m-%d %H:%M:%S")
targets = sorted("+31" + x[1:] for x in c["Doelnummer"].unique())
```

## Wrong: plus sign forgotten

```python
import pandas as pd
c = pd.read_excel("data/cdr_provider_c.xlsx", skiprows=4, dtype=str)
c = c[c["Datum"].notna()]
t = pd.to_datetime(c["Datum"] + " " + c["Tijd"], format="%d-%m-%Y %H:%M:%S")
n_rows = len(c)
n_targets = c["Doelnummer"].nunique()
first_event = t.min().strftime("%Y-%m-%d %H:%M:%S")
last_event = t.max().strftime("%Y-%m-%d %H:%M:%S")
targets = sorted("31" + x[1:] for x in c["Doelnummer"].unique())
```

## Hints

1. Reading with `header=None` shows you the sheet as it is. The column names are on the fifth line, so skip four lines: `skiprows=4`.
2. Read everything as text (`dtype=str`), so that `0605...` keeps its zero. Then drop the rows that have no date.
3. Give the date format explicitly: `format="%d-%m-%Y %H:%M:%S"`.

## Explanation

Three classic problems with spreadsheets meet here.

**Layout.** Title rows and closing lines are not data. Look at the raw sheet first (`header=None`), then decide what to skip. A footer that slips through can make every count off by one or two, or turn a numeric column into text.

**Leading zeros.** `Doelnummer` was stored as text in this workbook, so its zeros survived. Look at `Andere partij`, though: Excel stored it as a number, and the leading zero is gone from the file itself. `605345243` has to become `+31605345243`, and no `dtype` setting can bring the zero back. You will deal with that in the next exercise.

**Dates.** `01-06-2026` is 1 June in the Netherlands and 6 January in the United States. pandas cannot know which you mean. With `format=` you state it and get an error when a value does not fit, which is what you want. `errors="coerce"` hides such errors by turning them into empty values, as the second wrong answer shows.
