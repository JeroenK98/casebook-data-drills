# Casebook: Daily Drills in Investigative Data Analysis

A self-study course in data analysis for students, built around fictional case files.
One exercise a day, about 15 to 30 minutes, getting harder over about eighteen weeks.

Everything runs in the browser: Python (pandas, numpy, networkx, matplotlib) and SQL (SQLite)
through [Pyodide](https://pyodide.org). There is no server and no account. Progress is stored
in your own browser.

## The data is fictional

All datasets describe **Veldhaven**, an invented port city. Every person, company, phone number,
number plate, vessel, container and bank account in this repository was generated at random.
Identifiers are deliberately made so that they cannot match real ones:

- number plates contain a vowel or a Q, which real Dutch plates never do;
- phone numbers use the `+31 6 0` prefix, chosen as a visibly fictional range;
- IMEI, IMSI and container numbers use invented type, network and owner codes;
- coordinates lie in the North Sea, so no point is a real address.

Real places appear only as origin ports for cargo.

## Layout

| Folder | Contents |
| --- | --- |
| `generator/` | Seeded Python code that builds the fictional world and every dataset |
| `content/` | Exercises, case files, codebooks and reference notes, as plain text |
| `tools/` | Build script for the site and the test runner for all exercises |
| `docs/` | The published site (GitHub Pages) |

## Running locally

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install pandas numpy networkx matplotlib openpyxl
python -m generator            # rebuild all datasets into docs/data
python tools/build.py          # compile content/ into docs/exercises
python tools/test_exercises.py # check every solution and every known-wrong answer
python -m http.server -d docs  # then open http://localhost:8000
```

## Rules for yourself

The editor has no autocomplete on purpose. Use the official documentation, not an assistant.
The solution of each exercise unlocks only after a real attempt.

## Licence

Code: MIT. Exercises, text and data: CC BY 4.0. See `LICENSE`.
