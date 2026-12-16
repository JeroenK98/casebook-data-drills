"""Test every exercise: the reference solution must pass its own checks, and every known-wrong
answer (including the buggy starter of a Fix exercise) must fail them.

    python tools/test_exercises.py            # all
    python tools/test_exercises.py 12 13      # only these ids
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "docs" / "py"))
sys.path.insert(0, str(ROOT / "tools"))

import casebook  # noqa: E402
from build import parse_exercise  # noqa: E402


def attempt(ex, code, key):
    casebook._LAST.pop(key, None)
    report = casebook.run_user(key, code, ex["lang"], ex["setup"])
    res = casebook.run_checks(key, ex["check"], ex["solution"], ex["lang"], ex["setup"])
    return report, res


def test(ex):
    problems = []
    key = ex["id"]
    casebook._SOLUTIONS.pop(key, None)
    t = time.time()
    if ex["type"] == "brief":
        if not ex["model_answer"] or not ex["checklist"]:
            problems.append("brief exercise needs a model answer and a checklist")
        return problems, time.time() - t
    if ex["type"] == "predict":
        r = casebook.predict(ex["code"], ex["setup"], ex["expr"])
        if r["error"]:
            problems.append(f"predict code fails: {r['error']}")
        elif "answer" in ex and str(ex["answer"]) != "" and float(r["value"]) != float(ex["answer"]):
            problems.append(f"predict answer in front matter is {ex['answer']} but the code gives {r['value']}")
        return problems, time.time() - t
    report, res = attempt(ex, ex["solution"], key)
    if report["error"]:
        problems.append("solution raises: " + report["error"])
    elif not res["passed"]:
        problems.append("solution fails its own checks: " + "; ".join(r["msg"] for r in res["results"] if not r["ok"]))
    wrongs = list(ex.get("wrong", []))
    if ex["type"] == "fix":
        wrongs.insert(0, {"label": "the buggy starter", "code": ex["starter"]})
    if len(wrongs) < 2:
        problems.append(f"only {len(wrongs)} known-wrong answer(s); need at least 2")
    for w in wrongs:
        report, res = attempt(ex, w["code"], f"{key}-wrong")
        if res["passed"] and not report["error"]:
            problems.append(f"wrong answer '{w['label']}' passes the checks")
        else:
            msgs = [r["msg"] for r in res["results"] if not r["ok"]]
            w["feedback"] = report["error"].splitlines()[-1] if report["error"] else (msgs[0] if msgs else "")
    return problems, time.time() - t


def main():
    os.chdir(ROOT / "docs")
    files = sorted((ROOT / "content" / "exercises").glob("*.md"))
    only = {int(a) for a in sys.argv[1:] if a.isdigit()}
    verbose = "-v" in sys.argv
    bad = 0
    for p in files:
        ex = parse_exercise(p)
        if only and ex["id"] not in only:
            continue
        problems, secs = test(ex)
        status = "ok  " if not problems else "FAIL"
        print(f"{status} {ex['id']:3d} {ex['type']:9s} {ex['lang']:6s} {secs:5.1f}s  {ex['title']}")
        if verbose:
            for w in ex.get("wrong", []):
                print(f"        wrong '{w['label']}': {w.get('feedback', '')}")
        for pr in problems:
            print("        - " + pr)
        bad += bool(problems)
    print(f"\n{bad} exercise(s) with problems" if bad else "\nall exercises pass")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
