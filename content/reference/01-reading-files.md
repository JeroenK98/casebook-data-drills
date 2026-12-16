---
title: Reading files without losing anything
topic: files
---
Most errors start at `read_csv`. Look at the raw file first (the data panel shows the first lines), then read it deliberately.

| Problem | Symptom | Remedy |
| --- | --- | --- |
| Semicolon-separated | one column with everything in it | `sep=";"` |
| Identifiers read as numbers | leading `0` or `+` gone, `3.16e+10` | `dtype=str`, or `dtype={"col": str}` |
| Decimal comma, thousands dot (`1.234,56`) | amounts as text, or wrong by a factor 1000 | `decimal=",", thousands="."`, or clean as text first |
| Excel export with a title block | header in the wrong row, `Unnamed: 0` | `pd.read_excel(..., skiprows=n)` after looking at the sheet |
| Duplicate delivery | counts too high | `drop_duplicates()` and check how many rows went |
| Dates as text | sorting `01-02-2026` after `31-01-2026` | `pd.to_datetime(..., format="%d-%m-%Y")` |

**Habits.** After reading: `df.shape`, `df.dtypes`, `df.head()`, and `df.isna().sum()`. Write down how many rows you started with; every later step should explain where rows went.

Documentation: [read_csv](https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html), [read_excel](https://pandas.pydata.org/docs/reference/api/pandas.read_excel.html).
