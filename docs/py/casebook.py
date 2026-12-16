"""Casebook runtime: runs a learner's script or query in a clean namespace and checks the result.

The same module runs in the browser (Pyodide) and in the local test runner, so an exercise that
passes its tests locally behaves the same on the site.
"""
from __future__ import annotations

import base64
import contextlib
import io
import math
import sys
import traceback

_SOLUTIONS = {}   # exercise id -> namespace of the reference solution
_LAST = {}        # the learner's last namespace


# ------------------------------------------------------------------------------------ running
def _fresh():
    return {"__name__": "__main__", "__builtins__": __builtins__}


def _figures():
    """Collect open matplotlib figures as PNG data URIs, then close them."""
    if "matplotlib" not in sys.modules:
        return []
    import matplotlib.pyplot as plt
    out = []
    for num in plt.get_fignums():
        fig = plt.figure(num)
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=90, bbox_inches="tight")
        out.append("data:image/png;base64," + base64.b64encode(buf.getvalue()).decode())
    plt.close("all")
    return out


def _clean_tb(exc, filename):
    """Keep only the traceback lines that point into the learner's own code."""
    tb = traceback.extract_tb(exc.__traceback__)
    keep = [f for f in tb if f.filename == filename]
    lines = []
    for f in keep:
        lines.append(f'  line {f.lineno}: {f.line}')
    msg = "".join(traceback.format_exception_only(type(exc), exc)).strip()
    if lines:
        return "Traceback (your code):\n" + "\n".join(lines) + "\n" + msg
    return msg


def execute(code: str, lang: str = "python", setup: str = "", filename: str = "<your code>"):
    """Run setup and code in a fresh namespace. Returns (namespace, report dict)."""
    ns = _fresh()
    out = io.StringIO()
    report = {"stdout": "", "error": None, "figures": [], "result": None}
    try:
        import matplotlib
        matplotlib.use("Agg")
    except Exception:
        pass
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            if setup:
                exec(compile(setup, "<setup>", "exec"), ns)
        except Exception as e:  # a broken setup is a bug in the exercise, not the learner
            report["error"] = "Setup failed (this is a bug in the exercise):\n" + "".join(traceback.format_exception(e))
            report["stdout"] = out.getvalue()
            return ns, report
        try:
            if lang == "sql":
                import pandas as pd
                if not code.strip():
                    raise ValueError("The query is empty.")
                ns["result"] = pd.read_sql_query(code, ns["con"])
            else:
                exec(compile(code, filename, "exec"), ns)
        except Exception as e:
            if lang == "sql":
                report["error"] = "SQL error: " + str(e).split("\n")[0].replace("Execution failed on sql", "").strip()
            else:
                report["error"] = _clean_tb(e, filename)
    report["stdout"] = out.getvalue()[-20000:]
    report["figures"] = _figures()
    report["result"] = describe(ns)
    return ns, report


def describe(ns):
    """A short HTML preview of `result` and `answer`, if the learner defined them."""
    parts = []
    for name in ("result", "answer"):
        if name in ns:
            parts.append(f"<div class='var'><span class='varname'>{name}</span>{_html(ns[name])}</div>")
    return "".join(parts) or None


def _html(obj):
    try:
        import pandas as pd
        if isinstance(obj, pd.DataFrame):
            note = f"<p class='shape'>{len(obj):,} rows × {obj.shape[1]} columns</p>"
            return note + obj.head(30).to_html(classes="df", border=0, max_cols=20)
        if isinstance(obj, pd.Series):
            note = f"<p class='shape'>Series, {len(obj):,} values, name={obj.name!r}</p>"
            return note + obj.head(30).to_frame().to_html(classes="df", border=0)
    except Exception:
        pass
    import html
    if _is_np_number(obj):
        obj = obj.item()
    text = repr(obj)
    if len(text) > 3000:
        text = text[:3000] + " ..."
    return f"<pre>{html.escape(text)}</pre>"


def run_user(ex_id, code, lang="python", setup=""):
    ns, report = execute(code, lang, setup)
    _LAST[ex_id] = ns
    return report


def solution_ns(ex_id, solution, lang="python", setup=""):
    if ex_id not in _SOLUTIONS:
        ns, report = execute(solution, lang, setup, filename="<solution>")
        if report["error"]:
            raise RuntimeError("The reference solution failed: " + report["error"])
        _SOLUTIONS[ex_id] = ns
    return _SOLUTIONS[ex_id]


# ------------------------------------------------------------------------------------ checking
class Checker:
    """Collects check results. Each check returns True/False and adds a message."""

    def __init__(self, U, S):
        self.U, self.S = U, S
        self.results = []   # list of dicts: ok, msg, tag
        self.stop = False

    # -- basic
    def ok(self, cond, msg_ok, msg_fail, tag=None):
        if self.stop:
            return False
        self.results.append({"ok": bool(cond), "msg": msg_ok if cond else msg_fail, "tag": None if cond else tag})
        return bool(cond)

    def fail(self, msg, tag=None):
        self.results.append({"ok": False, "msg": msg, "tag": tag})
        self.stop = True
        return False

    def has(self, name, kind=None):
        """The learner's code must define `name` (optionally of a given kind: 'frame', 'series', 'number', 'str', 'list', 'dict', 'callable')."""
        if self.stop:
            return False
        if name not in self.U:
            return self.fail(f"Your code does not define a variable called `{name}`.", "naming")
        v = self.U[name]
        if v is Ellipsis:
            return self.fail(f"`{name}` is still `...`: replace the dots with your own code.", "naming")
        import pandas as pd
        kinds = {
            "frame": (lambda x: isinstance(x, pd.DataFrame), "a DataFrame"),
            "series": (lambda x: isinstance(x, pd.Series), "a Series"),
            "number": (lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) or _is_np_number(x), "a number"),
            "str": (lambda x: isinstance(x, str), "a string"),
            "list": (lambda x: isinstance(x, (list, tuple)), "a list"),
            "dict": (lambda x: isinstance(x, dict), "a dict"),
            "callable": (callable, "a function"),
            "set": (lambda x: isinstance(x, (set, frozenset, list, tuple)), "a set or list"),
        }
        if kind and not kinds[kind][0](v):
            return self.fail(f"`{name}` should be {kinds[kind][1]}, but it is a {type(v).__name__}.", "type")
        return True

    def value(self, name, expected=None, tol=1e-6, rel=False, msg=None, tag="value"):
        """Compare a scalar with the expected value (from the solution if not given)."""
        if self.stop or not self.has(name):
            return False
        exp = self.S[name] if expected is None else expected
        got = self.U[name]
        good = _close(got, exp, tol, rel)
        if good:
            return self.ok(True, f"`{name}` is correct.", "")
        hint = msg or ""
        if _is_num(got) and _is_num(exp):
            direction = "too high" if float(got) > float(exp) else "too low"
            return self.ok(False, "", f"`{name}` is {_fmt(got)}, which is {direction}. {hint}".strip(), tag)
        return self.ok(False, "", f"`{name}` is {_short(got)}, which is not right. {hint}".strip(), tag)

    def frame(self, name, expected=None, cols=None, sort=True, order=False, tol=1e-6, rows_msg=None, tag="value",
              ignore_index=True, check_dtype=False, case_cols=False):
        """Compare a DataFrame with the solution's. Checks columns, row count, then values."""
        import pandas as pd
        if self.stop or not self.has(name):
            return False
        got = self.U[name]
        exp = self.S[name] if expected is None else expected
        if isinstance(exp, pd.Series):
            if not isinstance(got, pd.Series):
                return self.fail(f"`{name}` should be a Series, but it is a {type(got).__name__}.", "type")
            exp = exp.reset_index()
            got = got.reset_index()
            if got.shape[1] == exp.shape[1]:
                got.columns = exp.columns  # the names of a Series and its index do not matter
        elif isinstance(got, pd.Series):
            got = got.reset_index()
        if not isinstance(got, pd.DataFrame):
            return self.fail(f"`{name}` should be a DataFrame, but it is a {type(got).__name__}.", "type")
        got = got.copy()
        exp = exp.copy()
        if _named_index(got) and not _named_index(exp):
            got = got.reset_index()
        if _named_index(exp) and not _named_index(got):
            exp = exp.reset_index()
        cols = cols or list(exp.columns)
        missing = [c for c in cols if c not in got.columns]
        if missing:
            have = ", ".join(f"`{c}`" for c in got.columns[:12])
            return self.fail(f"`{name}` is missing the column(s) {', '.join(f'`{c}`' for c in missing)}. It has: {have}.", "columns")
        if len(got) != len(exp):
            more = len(got) > len(exp)
            m = rows_msg if rows_msg else ("Are there duplicates, or is a filter missing?" if more else "Did a filter or a join drop rows?")
            return self.ok(False, "", f"`{name}` has {len(got):,} rows; expected {len(exp):,}. {m}", tag if tag != "value" else ("rows-extra" if more else "rows-missing"))
        g = got[cols].reset_index(drop=True)
        e = exp[cols].reset_index(drop=True)
        if sort and not order:
            try:
                g = g.sort_values(cols, kind="mergesort").reset_index(drop=True)
                e = e.sort_values(cols, kind="mergesort").reset_index(drop=True)
            except TypeError:
                g = g.astype(str).sort_values(cols).reset_index(drop=True)
                e = e.astype(str).sort_values(cols).reset_index(drop=True)
        for c in cols:
            bad = _column_diff(g[c], e[c], tol)
            if bad is not None:
                i = bad
                return self.ok(False, "", f"Column `{c}` differs from the expected result, for example in row {i}"
                                          f"{' (after sorting)' if sort and not order else ''}: got {_short(g[c].iloc[i])}, expected {_short(e[c].iloc[i])}.", tag)
        return self.ok(True, f"`{name}` matches the expected result ({len(got):,} rows).", "")

    def collection(self, name, expected=None, tag="value", ordered=False):
        """Compare a list-like answer; order ignored unless ordered=True."""
        if self.stop or not self.has(name):
            return False
        got = self.U[name]
        exp = self.S[name] if expected is None else expected
        if ordered:
            try:
                gl, el = [_norm_item(x) for x in got], [_norm_item(x) for x in exp]
            except TypeError:
                return self.fail(f"`{name}` should be a list of simple values.", "type")
            if gl == el:
                return self.ok(True, f"`{name}` is correct ({len(el)} items).", "")
            if len(gl) != len(el):
                return self.ok(False, "", f"`{name}` has {len(gl)} items; expected {len(el)}.", tag)
            i = next(i for i, (a, b) in enumerate(zip(gl, el)) if a != b)
            return self.ok(False, "", f"`{name}` differs at position {i}: got {_short(gl[i])}, expected {_short(el[i])}.", tag)
        try:
            gs, es = set(_norm_item(x) for x in got), set(_norm_item(x) for x in exp)
        except TypeError:
            return self.fail(f"`{name}` should be a list or set of simple values.", "type")
        if gs == es:
            return self.ok(True, f"`{name}` is correct ({len(es)} items).", "")
        extra, miss = gs - es, es - gs
        parts = []
        if miss:
            parts.append(f"{len(miss)} expected item(s) missing")
        if extra:
            parts.append(f"{len(extra)} item(s) that should not be there, e.g. {_short(sorted(extra, key=str)[0])}")
        return self.ok(False, "", f"`{name}` is not right: " + "; ".join(parts) + ".", tag)

    def report(self):
        passed = bool(self.results) and all(r["ok"] for r in self.results) and not self.stop
        return {"passed": passed, "results": self.results}


def _named_index(df):
    return any(n is not None for n in df.index.names)


def _is_np_number(x):
    try:
        import numpy as np
        return isinstance(x, (np.integer, np.floating))
    except Exception:
        return False


def _is_num(x):
    return (isinstance(x, (int, float)) and not isinstance(x, bool)) or _is_np_number(x)


def _close(a, b, tol, rel=False):
    if _is_num(a) and _is_num(b):
        a, b = float(a), float(b)
        if math.isnan(a) and math.isnan(b):
            return True
        return abs(a - b) <= (tol * max(1.0, abs(b)) if rel else tol)
    try:
        import pandas as pd
        if isinstance(a, pd.Timestamp) or isinstance(b, pd.Timestamp):
            return pd.Timestamp(a) == pd.Timestamp(b)
    except Exception:
        pass
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_close(x, y, tol, rel) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_close(a[k], b[k], tol, rel) for k in a)
    return a == b


def _norm_item(x):
    if _is_num(x):
        f = float(x)
        return int(f) if f.is_integer() else round(f, 6)
    if isinstance(x, tuple):
        return tuple(_norm_item(v) for v in x)
    return x


def _column_diff(g, e, tol):
    import numpy as np
    import pandas as pd
    if pd.api.types.is_numeric_dtype(e) and pd.api.types.is_numeric_dtype(g) and not pd.api.types.is_bool_dtype(e):
        gv, ev = g.to_numpy(dtype=float), e.to_numpy(dtype=float)
        both_nan = np.isnan(gv) & np.isnan(ev)
        diff = ~both_nan & ~(np.abs(gv - ev) <= tol * np.maximum(1, np.abs(ev)))
    elif pd.api.types.is_datetime64_any_dtype(e) or pd.api.types.is_datetime64_any_dtype(g):
        try:
            gg, ee = pd.to_datetime(g), pd.to_datetime(e)
            if getattr(gg.dt, "tz", None) is not None and getattr(ee.dt, "tz", None) is None:
                return 0
            diff = ~((gg == ee) | (gg.isna() & ee.isna())).to_numpy()
        except Exception:
            diff = (g.astype(str) != e.astype(str)).to_numpy()
    else:
        gn, en = g.isna().to_numpy(), e.isna().to_numpy()
        ga = g.astype(object).map(lambda x: None if x is None or (isinstance(x, float) and x != x) else _norm_item(x))
        ea = e.astype(object).map(lambda x: None if x is None or (isinstance(x, float) and x != x) else _norm_item(x))
        same = np.array([a == b for a, b in zip(ga, ea)], dtype=bool)
        diff = ~((gn & en) | (~gn & ~en & same))
    idx = np.flatnonzero(diff)
    return int(idx[0]) if len(idx) else None


def _fmt(x):
    if _is_num(x):
        f = float(x)
        return f"{int(f):,}" if f.is_integer() else f"{f:,.4g}"
    return repr(x)


def _short(x):
    if _is_np_number(x):
        x = x.item()
    try:
        import pandas as pd
        if isinstance(x, pd.Timestamp):
            x = str(x)
    except Exception:
        pass
    s = repr(x)
    return s if len(s) < 80 else s[:77] + "..."


def run_checks(ex_id, check_code, solution, lang="python", setup=""):
    """Check the learner's last run against the solution."""
    import pandas as pd  # noqa: F401
    if ex_id not in _LAST:
        return {"passed": False, "results": [{"ok": False, "msg": "Run your code first.", "tag": None}]}
    U = _LAST[ex_id]
    try:
        S = solution_ns(ex_id, solution, lang, setup)
    except RuntimeError as e:
        return {"passed": False, "results": [{"ok": False, "msg": str(e), "tag": None}]}
    c = Checker(U, S)
    env = {"c": c, "U": U, "S": S, "pd": pd}
    try:
        import numpy as np
        env["np"] = np
    except Exception:
        pass
    try:
        exec(compile(check_code, "<check>", "exec"), env)
    except Exception as e:
        c.results.append({"ok": False, "msg": "A check could not run on your result: "
                          + "".join(traceback.format_exception_only(type(e), e)).strip(), "tag": "error"})
        c.stop = True
    return c.report()


def predict(code, setup, expr):
    """Run the given code and evaluate an expression in its namespace (Predict exercises)."""
    ns, report = execute(code, "python", setup)
    if report["error"]:
        return {"error": report["error"], "value": None, "report": report}
    try:
        v = eval(expr, ns)
    except Exception as e:
        return {"error": str(e), "value": None, "report": report}
    if _is_num(v):
        v = float(v)
    return {"error": None, "value": v if isinstance(v, (int, float, str, bool)) else repr(v), "report": report}


# --------------------------------------------------------------------------- shared loaders
def _e164(number):
    if not isinstance(number, str) or number.strip() == "":
        return None
    n = number.strip().replace(" ", "")
    if n.endswith(".0"):
        n = n[:-2]
    if n.startswith("+"):
        return n
    if n.startswith("00"):
        return "+" + n[2:]
    if n.startswith("0"):
        return "+31" + n[1:]
    if n.startswith("31"):
        return "+" + n
    return "+31" + n          # provider C lost the leading zero of the other party


_CALLS_CACHE = {}


def load_calls(data="data"):
    """Cached wrapper: building the table takes a few seconds, so it is done once per session."""
    if data not in _CALLS_CACHE:
        _CALLS_CACHE[data] = _build_calls(data)
    return _CALLS_CACHE[data].copy()


def _build_calls(data="data"):
    """The three providers' records in one table (the method of 'Three providers, one table').

    Columns: provider, target, other, direction, start_local (naive, Dutch time), duration_s,
    event_type (voice/sms/data), cell_id, imei. Provider B's duplicate delivery is removed.
    """
    import pandas as pd
    a = pd.read_csv(f"{data}/cdr_provider_a.csv", dtype=str)
    out = a["a_number"] == a["target"]
    A = pd.DataFrame({
        "provider": "A", "target": a["target"],
        "other": a["b_number"].where(out, a["a_number"]),
        "direction": out.map({True: "out", False: "in"}),
        "start_local": pd.to_datetime(a["start_local"]),
        "duration_s": a["duration_s"].astype(int), "event_type": a["event_type"],
        "cell_id": a["cell_id"].astype(int), "imei": a["imei"],
    })
    b = pd.read_csv(f"{data}/cdr_provider_b.csv", sep=";", dtype=str).drop_duplicates()
    start = pd.to_datetime(b["START_UTC"], utc=True)
    end = pd.to_datetime(b["END_UTC"], utc=True)
    ob = b["DIRECTION"] == "O"
    B = pd.DataFrame({
        "provider": "B", "target": b["TARGET_MSISDN"].map(_e164),
        "other": b["B_NR"].where(ob, b["A_NR"]).map(_e164),
        "direction": ob.map({True: "out", False: "in"}),
        "start_local": start.dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None),
        "duration_s": (end - start).dt.total_seconds().astype(int),
        "event_type": b["TYPE"].map({"MOC/MTC": "voice", "SMS": "sms", "GPRS": "data"}),
        "cell_id": b["CELL_START"].astype(int), "imei": b["IMEI"],
    })
    c = pd.read_excel(f"{data}/cdr_provider_c.xlsx", skiprows=4, dtype=str)
    c = c[c["Datum"].notna()]
    C = pd.DataFrame({
        "provider": "C", "target": c["Doelnummer"].map(_e164),
        "other": c["Andere partij"].map(_e164),
        "direction": c["Richting"].map({"uitgaand": "out", "inkomend": "in"}),
        "start_local": pd.to_datetime(c["Datum"] + " " + c["Tijd"], format="%d-%m-%Y %H:%M:%S"),
        "duration_s": c["Duur (sec)"].astype(int),
        "event_type": c["Soort"].map({"spraak": "voice", "sms": "sms", "data": "data"}),
        "cell_id": c["Celid"].astype(int), "imei": c["IMEI"],
    })
    calls = pd.concat([A, B, C], ignore_index=True)
    return calls.sort_values(["start_local", "target"]).reset_index(drop=True)


KWIK_LINE = r"^\[(\d{2}-\d{2}-\d{4}), (\d{2}:\d{2}:\d{2})\] ([^:]+): (.*)$"


def read_kwik(path):
    """One Kwik text export as a table (the method of 'Reading a chat export').

    Columns: chat, time (as the device's clock showed it), sender, text.
    """
    import re
    import pandas as pd
    rows, chat = [], None
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            head = re.match(r"^===== Chat: (.*) =====$", line)
            if head:
                chat = head.group(1)
                continue
            m = re.match(KWIK_LINE, line)
            if m:
                rows.append((chat, m.group(1) + " " + m.group(2), m.group(3), m.group(4)))
            elif line and rows:
                c, t, s, x = rows[-1]
                rows[-1] = (c, t, s, x + "\n" + line)
    df = pd.DataFrame(rows, columns=["chat", "time", "sender", "text"])
    df["time"] = pd.to_datetime(df["time"], format="%d-%m-%Y %H:%M:%S")
    return df


def read_relay(path):
    """One Relay JSON export as a table (the method of 'Relay in JSON'), times in Dutch local time."""
    import json
    import pandas as pd
    with open(path, encoding="utf-8") as f:
        js = json.load(f)
    chats = pd.DataFrame(js["chats"])[["chat_id", "title"]].rename(columns={"title": "chat"})
    m = pd.DataFrame(js["messages"]).merge(chats, on="chat_id", how="left", validate="many_to_one")
    m["time"] = (pd.to_datetime(m["timestamp_ms"], unit="ms", utc=True)
                 .dt.tz_convert("Europe/Amsterdam").dt.tz_localize(None))
    m["text"] = m["body"].fillna("Dit bericht is verwijderd").replace("<image>", "<Media weggelaten>")
    return m[["chat", "time", "sender", "text"]]


def load_messages(data="data"):
    """All four device exports in one table: device, chat, time, sender, text.

    Times are as each device's clock showed them: device_03 is NOT corrected here.
    """
    import pandas as pd
    parts = []
    for dev, fn, reader in (("device_01", "device_01_kwik.txt", read_kwik), ("device_02", "device_02_relay.json", read_relay),
                            ("device_03", "device_03_kwik.txt", read_kwik), ("device_04", "device_04_relay.json", read_relay)):
        parts.append(reader(f"{data}/messages/{fn}").assign(device=dev))
    return pd.concat(parts, ignore_index=True)[["device", "chat", "time", "sender", "text"]]
