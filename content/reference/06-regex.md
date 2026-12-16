---
title: Regular expressions for identifiers
topic: text
---
Write the pattern loosely, then normalise.

| Identifier | Loose pattern | Normalise |
| --- | --- | --- |
| Container (ISO 6346) | `[A-Za-z]{4}[\s-]?\d{6}\s?\d` | remove spaces and dashes, upper case, check digit |
| Dutch mobile | `(?:\+31\s?\|0031\s?\|0)6[\s-]?\d{8}` and spoken forms like `6xx xxx xxx` | digits only, then `+316...` |
| Plate | letters and digits in groups with dashes | remove dashes, upper case; compare allowing one misread character |
| IBAN (NL) | `NL\d{2}\s?[A-Z]{4}(?:\s?\d){10}` | remove spaces, upper case |
| Amount in Dutch | `\d{1,3}(?:\.\d{3})*,\d{2}` | remove `.`, replace `,` by `.` |

**pandas.** `s.str.contains(pat)`, `s.str.extract(pat)` (first match, groups as columns), `s.str.findall(pat)` with `explode()` for all matches, `s.str.replace(pat, repl, regex=True)`.

**Anchors and boundaries.** `^` and `$` for whole lines, `\b` for word boundaries, so that `kantoor` does not match `kantoorartikelen`.

**Words.** `[^\W\d_]+` matches words of letters only, including accented letters.

**Test on the data.** Count matches per pattern, and read a sample of matches *and* non-matches. A pattern that finds nothing in one chat may be right, or may be too strict.

Documentation: [re](https://docs.python.org/3/library/re.html), [regex101](https://regex101.com) for testing patterns.
