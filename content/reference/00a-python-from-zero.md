---
title: Python and pandas from zero
topic: start here
---
Everything the first weeks use, in one page. Each exercise also has a box *New in this exercise* the first time something is used.

## Running code here

Every run starts from a clean slate: the whole script runs from top to bottom, and nothing is remembered from the previous run. `print(x)` shows a value. The last line of a script, if it is a table, is shown as a table.

## Values and names

```python
n = 12                    # a whole number (int)
share = 0.25              # a decimal number (float)
number = "+31600000001"   # text (str), always in quotes
ok = True                 # True or False (bool)
nothing = None            # "no value"
```

`=` gives a value a name. `==` asks whether two values are equal.

## Lists, dictionaries and sets

```python
plates = ["80-FAG-8", "JD-250-I"]         # a list: ordered, starts at position 0
plates[0]                                  # "80-FAG-8"
len(plates)                                # 2

owner = {"80-FAG-8": "company", "JD-250-I": "rental"}   # a dictionary: key -> value
owner["JD-250-I"]                          # "rental"

seen = {"A", "B"} & {"B", "C"}             # a set: unique values; & is "in both"  -> {"B"}
```

## Conditions, loops and functions

```python
if n > 10:
    print("many")
else:
    print("few")

for p in plates:                 # repeat for every element
    print(p.replace("-", ""))

def bare(plate):                 # a function: a named piece of code
    """Plate without dashes."""
    return plate.replace("-", "")

bare("80-FAG-8")                 # "80FAG8"
```

Indentation (four spaces) marks what belongs to the `if`, the `for` or the `def`.

## pandas: tables

`import pandas as pd` makes the pandas library available under the short name `pd`.

```python
df = pd.read_csv("data/anpr_cameras.csv")    # read a file into a DataFrame (a table)
df.shape                                      # (rows, columns)
df.head()                                     # the first five rows
df.dtypes                                     # the type of each column
df["camera_id"]                               # one column (a Series)
df[["camera_id", "name"]]                     # several columns: a list inside the brackets
```

**Selecting rows** with a condition: the condition gives True or False per row, and the table keeps the True rows.

```python
north = df[df["lat"] > 52.17]
both = df[(df["lat"] > 52.17) & (df["lon"] < 3.2)]    # & is "and", | is "or"; brackets around each part
```

**Counting and summarising**

```python
df["road_to"].value_counts()          # how often each value occurs
df["road_to"].nunique()               # how many different values
df["lat"].mean(), df["lat"].max()     # one number from a column
```

**Per group**

```python
df.groupby("road_to")["camera_id"].count()          # count per group
df.sort_values("lat", ascending=False)               # sort, highest first
```

## Reading error messages

Read the **last line** first: it says what went wrong (`KeyError: 'Target'` means there is no column with that exact name). The lines above show where. Then print the thing you are working with, for example `print(df.columns)`.

## Further

- [pandas: 10 minutes to pandas](https://pandas.pydata.org/docs/user_guide/10min.html)
- [The Python tutorial](https://docs.python.org/3/tutorial/index.html), sections 3 to 5
