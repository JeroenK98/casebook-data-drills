"""Compile content/ into JSON for the site.

    python tools/build.py

Exercises are Markdown files with a front-matter block and level-2 sections:

    ---
    id: 12
    title: ...
    type: build | fix | predict | translate | brief
    lang: python | sql
    week: 3
    data: [cdr_provider_a.csv]
    ---
    ## Task          Markdown
    ## Setup         ```python``` run before the learner's code and the solution (optional)
    ## Starter       ```python``` or ```sql``` shown in the editor
    ## Solution      reference solution
    ## Check         ```python``` using the checker `c`
    ## Wrong: label  a plausible wrong answer that the checks must reject (several allowed)
    ## Hints         numbered list
    ## Explanation   Markdown, shown with the solution
    ## Model answer  Markdown (brief exercises)
    ## Checklist     list (brief exercises)
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
DOCS = ROOT / "docs"


def front_matter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise ValueError("missing front matter")
    meta = {}
    for line in m.group(1).splitlines():
        if not line.strip():
            continue
        k, v = line.split(":", 1)
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            v = [x.strip() for x in v[1:-1].split(",") if x.strip()]
        elif len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1]
        elif re.fullmatch(r"-?\d+", v):
            v = int(v)
        meta[k.strip()] = v
    return meta, text[m.end():]


def sections(body):
    parts = re.split(r"^## (.+)$", body, flags=re.M)
    out = {}
    for i in range(1, len(parts), 2):
        out.setdefault(parts[i].strip(), []).append(parts[i + 1].strip("\n"))
    return out


def code_of(block):
    m = re.search(r"```[a-z]*\n(.*?)```", block, re.S)
    return m.group(1).rstrip() + "\n" if m else ""


def items_of(block):
    return [re.sub(r"^\s*(\d+\.|-)\s+", "", l).strip() for l in block.splitlines() if re.match(r"^\s*(\d+\.|-)\s+", l)]


def parse_exercise(path):
    meta, body = front_matter(path.read_text(encoding="utf-8"))
    sec = sections(body)
    ex = dict(meta)
    ex["slug"] = path.stem
    ex["task"] = sec.get("Task", [""])[0]
    ex["new"] = sec.get("New", [""])[0]
    ex["setup"] = code_of(sec["Setup"][0]) if "Setup" in sec else ""
    ex["starter"] = code_of(sec["Starter"][0]) if "Starter" in sec else ""
    ex["solution"] = code_of(sec["Solution"][0]) if "Solution" in sec else ""
    ex["check"] = code_of(sec["Check"][0]) if "Check" in sec else ""
    ex["code"] = code_of(sec["Code"][0]) if "Code" in sec else ""  # predict exercises
    ex["hints"] = items_of(sec["Hints"][0]) if "Hints" in sec else []
    ex["explanation"] = sec.get("Explanation", [""])[0]
    ex["model_answer"] = sec.get("Model answer", [""])[0]
    ex["checklist"] = items_of(sec["Checklist"][0]) if "Checklist" in sec else []
    ex["wrong"] = []
    for k, v in sec.items():
        if k.startswith("Wrong:"):
            for block in v:
                ex["wrong"].append({"label": k[6:].strip(), "code": code_of(block)})
    ex.setdefault("lang", "python")
    ex.setdefault("data", [])
    ex.setdefault("minutes", 20)
    ex["data"] = data_files(ex)
    return ex


HELPER_FILES = {
    "load_calls(": ["cdr_provider_a.csv", "cdr_provider_b.csv", "cdr_provider_c.xlsx"],
    "load_messages(": ["messages/device_01_kwik.txt", "messages/device_02_relay.json",
                       "messages/device_03_kwik.txt", "messages/device_04_relay.json"],
}


def data_files(ex):
    """Every file the browser must download before the exercise runs.

    Folders in the front matter become their files; files named in the code ("data/...") and the
    files behind the shared loaders are added, so an exercise works on its own in a fresh session.
    """
    root = DOCS / "data"
    out = []

    def add(name):
        name = name.strip().strip("/")
        if (root / name).is_dir():
            for f in sorted((root / name).rglob("*")):
                if f.is_file():
                    add(f.relative_to(root).as_posix())
        elif name and name not in out:
            if not (root / name).is_file():
                sys.exit(f"exercise {ex.get('id')}: data file {name} does not exist")
            out.append(name)

    for d in ex.get("data") or []:
        add(d)
    code = "\n".join(str(ex.get(k) or "") for k in ("setup", "solution", "starter", "code"))
    for call, files in HELPER_FILES.items():
        if call in code:
            for f in files:
                add(f)
    for m in re.finditer(r"""data/([\w./-]+\.(?:csv|xlsx|json|txt))""", code):
        add(m.group(1))
    return out


def build_exercises():
    out = DOCS / "exercises"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.json"):
        old.unlink()
    index = []
    exs = []
    for p in sorted((CONTENT / "exercises").glob("*.md")):
        try:
            ex = parse_exercise(p)
        except Exception as e:
            sys.exit(f"{p.name}: {e}")
        exs.append(ex)
    ids = [e["id"] for e in exs]
    if len(ids) != len(set(ids)):
        sys.exit("duplicate exercise ids")
    for ex in sorted(exs, key=lambda e: e["id"]):
        (out / f"{ex['id']:03d}.json").write_text(json.dumps({k: v for k, v in ex.items() if k != "wrong"}, ensure_ascii=False))
        index.append({k: ex.get(k) for k in ("id", "slug", "title", "type", "lang", "week", "phase", "data", "skills",
                                              "minutes", "case", "day")})
    return index


def build_catalog():
    """Codebooks plus row counts, sizes and a preview of each dataset."""
    import pandas as pd
    data = DOCS / "data"
    cat = []
    for p in sorted((CONTENT / "codebooks").glob("*.md")):
        meta, body = front_matter(p.read_text(encoding="utf-8"))
        f = data / meta["file"]
        entry = dict(meta, slug=p.stem, body=body.strip())
        if f.is_dir():
            files = sorted(x for x in f.iterdir() if x.is_file())
            entry["files"] = [{"name": meta["file"] + x.name, "bytes": x.stat().st_size} for x in files]
            entry["bytes"] = sum(x.stat().st_size for x in files)
            entry["preview"] = None
        else:
            entry["bytes"] = f.stat().st_size
            if f.suffix == ".csv":
                sep = ";" if f.read_text(encoding="utf-8")[:2000].split("\n")[0].count(";") > 2 else ","
                df = pd.read_csv(f, sep=sep, dtype=str, keep_default_na=False)
                entry["rows"] = len(df)
                entry["columns"] = list(df.columns)
                entry["sep"] = sep
                entry["preview"] = df.head(8).to_html(classes="df", border=0, index=False)
                documented = set(re.findall(r"^\| ([^|]+) \|", body, re.M))
                names = set()
                for d in documented:
                    names.update(x.strip() for x in d.split(","))
                undocumented = [c for c in df.columns if c not in names]
                if undocumented:
                    print(f"  note: {p.name} does not document {undocumented}")
            else:
                xl = pd.read_excel(f, sheet_name=None, header=None, dtype=str)
                first = next(iter(xl.values()))
                entry["sheets"] = len(xl)
                entry["rows"] = int(sum(len(v) for v in xl.values()))
                entry["preview"] = first.head(10).fillna("").to_html(classes="df", border=0, index=False, header=False)
        cat.append(entry)
    (data / "catalog.json").write_text(json.dumps(cat, ensure_ascii=False))
    return cat


def build_reference():
    out = []
    for p in sorted((CONTENT / "reference").glob("*.md")):
        meta, body = front_matter(p.read_text(encoding="utf-8"))
        out.append(dict(meta, slug=p.stem, body=body.strip()))
    (DOCS / "reference.json").write_text(json.dumps(out, ensure_ascii=False))
    return out


def build_cases():
    out = []
    for p in sorted((CONTENT / "cases").glob("*.md")):
        meta, body = front_matter(p.read_text(encoding="utf-8"))
        out.append(dict(meta, slug=p.stem, body=body.strip()))
    (DOCS / "cases.json").write_text(json.dumps(out, ensure_ascii=False))
    return out


def stamp_service_worker():
    """Name the offline cache after the data, so a regenerated dataset replaces the cached copy."""
    h = hashlib.sha256()
    for f in sorted((DOCS / "data").rglob("*")):
        if f.is_file():
            h.update(f.relative_to(DOCS).as_posix().encode())
            h.update(f.read_bytes())
    for f in ("py/casebook.py", "js/worker.js"):
        h.update((DOCS / f).read_bytes())
    sw = DOCS / "sw.js"
    text = sw.read_text(encoding="utf-8")
    sw.write_text(re.sub(r'const VERSION = "[^"]*";', f'const VERSION = "casebook-{h.hexdigest()[:10]}";', text), encoding="utf-8")


def main():
    idx = build_exercises()
    cat = build_catalog()
    ref = build_reference()
    cases = build_cases()
    course = {"exercises": idx}
    (DOCS / "course.json").write_text(json.dumps(course, ensure_ascii=False))
    stamp_service_worker()
    print(f"{len(idx)} exercises, {len(cat)} datasets, {len(ref)} reference notes, {len(cases)} case files")


if __name__ == "__main__":
    main()
