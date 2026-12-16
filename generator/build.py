"""Run the whole simulation and write every dataset in its export format."""
from __future__ import annotations

import json
import shutil
import time as _time
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from .common import CAMERA_POS, rng_for, local_to_utc
from .messages import build_messages
from .money import build_money
from .port import build_port
from .story import build_story
from .telecom import build_telecom
from .vehicles import build_vehicles
from .work import build_work, write_roster_xlsx
from .world import build_world

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "data"


def _date_cols(df):
    for c in df.columns:
        if df[c].dtype == object and len(df) and isinstance(df[c].dropna().iloc[0] if df[c].notna().any() else None, date):
            df[c] = df[c].map(lambda v: v.isoformat() if isinstance(v, date) else v)
    return df


def write_csv(df: pd.DataFrame, name: str, **kw):
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    _date_cols(df.copy()).to_csv(path, index=False, date_format="%Y-%m-%d %H:%M:%S", **kw)
    return path


def notation(rng, num: str) -> str:
    """Provider B writes numbers in whatever form the switch logged them."""
    r = rng.random()
    if r < 0.5:
        return "00" + num[1:]
    if r < 0.85:
        return "0" + num[3:]
    return num[1:]


def _recycle_numbers(subs, cdr, w, rng):
    """Numbers get reissued. Give a few contact numbers an earlier owner, and transfer one
    to a housemate in the middle of the period, so that 'who had this number then?' matters."""
    subs = subs.copy()
    a = cdr[cdr.provider == "A"]
    targets = set(cdr.target)
    seen = pd.concat([a.a_number, a.b_number]).dropna()
    counts = seen[~seen.isin(targets)].value_counts()
    single = subs.msisdn.value_counts()
    single = set(single[single == 1].index)
    owned = subs[subs.owner_person_id.notna() & subs.msisdn.isin(single)].set_index("msisdn")
    cand = sorted(n for n in counts.index if n in owned.index and counts[n] >= 4)
    rng.shuffle(cand)
    persons = w.persons
    housemates = persons.groupby("address_id").person_id.apply(list)
    new_rows = []
    # one transfer to a housemate within the period, for a number active before and after 15 March
    t_local = a.start_local.astype(str)
    for n in cand:
        owner = owned.loc[n, "owner_person_id"]
        addr = persons.set_index("person_id").loc[owner, "address_id"]
        mates = [p for p in housemates.get(addr, []) if p != owner]
        before = ((a.a_number == n) | (a.b_number == n)) & (t_local < "2026-03-16")
        after = ((a.a_number == n) | (a.b_number == n)) & (t_local >= "2026-03-16")
        if mates and before.sum() >= 3 and after.sum() >= 3:
            i = subs.index[subs.msisdn == n][0]
            subs.loc[i, "end_date"] = "2026-03-15"
            row = subs.loc[i].copy()
            row["start_date"], row["end_date"], row["owner_person_id"] = "2026-03-16", None, mates[0]
            new_rows.append(row)
            cand.remove(n)
            break
    # earlier owners, before the period
    pool = persons.person_id.tolist()
    for n in cand[:6]:
        i = subs.index[subs.msisdn == n][0]
        new_start = pd.Timestamp("2023-01-01") + pd.Timedelta(days=int(rng.integers(0, 900)))
        cur = pd.Timestamp(subs.loc[i, "start_date"])
        if cur < new_start:
            subs.loc[i, "start_date"] = new_start.strftime("%Y-%m-%d")
        else:
            new_start = cur
        old = subs.loc[i].copy()
        old_end = new_start - pd.Timedelta(days=int(rng.integers(90, 240)))
        old["start_date"] = (old_end - pd.Timedelta(days=int(rng.integers(700, 3000)))).strftime("%Y-%m-%d")
        old["end_date"] = old_end.strftime("%Y-%m-%d")
        old["owner_person_id"] = pool[int(rng.integers(0, len(pool)))]
        old["imsi"] = old["imsi"][:5] + str(rng.integers(10**9, 10**10 - 1))
        new_rows.append(old)
    return pd.concat([subs, pd.DataFrame(new_rows)], ignore_index=True)


def main():
    t0 = _time.time()
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    w = build_world()
    s = build_story(w)
    port = build_port(w, s)
    work = build_work(w, s)
    veh = build_vehicles(w, s, work["actual"])
    tel = build_telecom(w, s, work["actual"], veh)
    money = build_money(w, s)
    files, chat_contacts = build_messages(w, s, port)
    rng = rng_for("exports")
    print(f"simulated in {_time.time() - t0:.1f}s")

    # ------------------------------------------------------------- reference registers
    write_csv(w.persons, "persons.csv")
    write_csv(w.addresses.drop(columns=["zone", "node"]), "addresses.csv")
    comp = w.companies.drop(columns=["key", "kind"]).rename(columns={"founded": "registered_on", "dissolved": "dissolved_on"})
    write_csv(comp.sort_values("register_number"), "company_register.csv")
    write_csv(w.officers.rename(columns={"start": "from_date", "end": "to_date"}), "company_officers.csv")
    write_csv(w.accounts, "accounts.csv")
    write_csv(w.vehicles.sort_values("plate"), "vehicle_register.csv")
    staff = w.workers.merge(w.persons[["person_id", "first_name", "last_name", "date_of_birth"]], on="person_id")
    staff = staff[["personnel_no", "person_id", "first_name", "last_name", "date_of_birth", "employer", "role", "team",
                   "shift_pattern", "badge_id", "employed_since"]]
    write_csv(staff, "staff_register.csv")

    # ------------------------------------------------------------- telecom
    cells = w.cells[["cell_id", "site_id", "lac", "technology", "azimuth", "beam_width", "lat", "lon", "valid_from", "valid_to"]]
    write_csv(cells.sort_values("cell_id"), "cell_sites.csv")
    subs = tel["subscriptions"].rename(columns={"start": "start_date", "end": "end_date"})
    subs = _recycle_numbers(subs, tel["cdr"], w, rng_for("recycle"))
    write_csv(subs.sort_values(["start_date", "msisdn"]), "subscriptions.csv")
    write_csv(tel["handsets"].sort_values(["imsi", "first_seen"]), "handset_history.csv")
    cdr = tel["cdr"]
    a = cdr[cdr.provider == "A"].sort_values("start_local")
    write_csv(a[["target", "a_number", "b_number", "start_local", "duration_s", "event_type", "cell_id", "imei", "imsi"]],
              "cdr_provider_a.csv")
    b = cdr[cdr.provider == "B"].sort_values("start_local").copy()
    start_utc = b.start_local.map(local_to_utc)
    b_out = pd.DataFrame({
        "TARGET_MSISDN": b.target.map(lambda n: n[1:]),
        "A_NR": b.a_number.map(lambda n: notation(rng, n) if n else ""),
        "B_NR": b.b_number.map(lambda n: notation(rng, n) if n else ""),
        "START_UTC": start_utc.map(lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")),
        "END_UTC": (start_utc + pd.to_timedelta(b.duration_s, unit="s")).map(lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")),
        "TYPE": b.event_type.map({"voice": "MOC/MTC", "sms": "SMS", "data": "GPRS"}),
        "CELL_START": b.cell_id,
        "CELL_END": np.where((b.event_type == "voice") & (rng.random(len(b)) < 0.15), b.cell_id + rng.integers(1, 3, len(b)), b.cell_id),
        "IMEI": b.imei,
        "DIRECTION": b.direction.map({"out": "O", "in": "I"}),
    })
    # overlapping deliveries: the request for one number was answered twice for two weeks in March
    dup = b_out[(b_out.START_UTC >= "2026-03-09") & (b_out.START_UTC < "2026-03-23")]
    b_out = pd.concat([b_out, dup]).sort_values("START_UTC")
    write_csv(b_out, "cdr_provider_b.csv", sep=";")
    _write_provider_c(cdr[cdr.provider == "C"].sort_values("start_local"), OUT / "cdr_provider_c.xlsx")
    write_csv(tel["dump"], "cell_dump_vct.csv")

    # ------------------------------------------------------------- vehicles
    cams = pd.DataFrame([dict(camera_id=k, name=v[5], lat=v[0], lon=v[1], road_from=v[2], road_to=v[3]) for k, v in CAMERA_POS.items()])
    write_csv(cams, "anpr_cameras.csv")
    write_csv(veh["anpr"], "anpr_reads.csv")
    write_csv(veh["gps"], "gps_tracker.csv")
    inst = pd.DataFrame([
        dict(device_id="GT-4471", plate=s.lead_car, installed="2026-04-08 02:40", removed="2026-06-01 09:00", note="placed under rear bumper"),
        dict(device_id="GT-4472", plate=s.trk_car, installed="2026-04-01 03:15", removed="2026-06-01 09:30", note=""),
        dict(device_id="GT-3305", plate=s.truth["tracker_rh_car"], installed="2026-04-01 04:05", removed="2026-04-22 03:50",
             note="removed: subject no longer of interest"),
    ])
    write_csv(inst, "tracker_installations.csv")
    persons = w.persons.set_index("person_id")
    rent = veh["rentals"].copy()

    def renter_name(pid):
        p = persons.loc[pid]
        r = rng.random()
        if r < 0.5:
            return f"{p.first_name} {p.last_name}"
        if r < 0.75:
            return f"{p.last_name.upper()}, {p.first_name}"
        if r < 0.9:
            return f"{p.first_name[0]}. {p.last_name}"
        return f"{p.first_name} {p.last_name}".lower()

    rent["renter_name"] = rent.renter_person_id.map(renter_name)
    rent["renter_date_of_birth"] = rent.renter_person_id.map(lambda pid: persons.loc[pid].date_of_birth.strftime("%d-%m-%Y"))
    rent["out"] = pd.to_datetime(rent.out).dt.floor("min")
    rent["returned"] = pd.to_datetime(rent.returned).dt.floor("min")
    rent = rent.reset_index(drop=True)
    rent.insert(0, "contract_no", [f"RV-{26000 + i * 7}" for i in range(len(rent))])
    write_csv(rent[["contract_no", "plate", "renter_name", "renter_date_of_birth", "out", "returned", "branch"]], "vehicle_rentals.csv")

    # ------------------------------------------------------------- port
    write_csv(port["vessel_calls"], "vessel_calls.csv")
    write_csv(port["ais"], "ais_positions.csv")
    man = port["manifests"].drop(columns=[c for c in port["manifests"].columns if c.startswith("x_")] + ["consignee_register", "terminal"])
    man["hs_code"] = man.hs_code.astype(int)  # the leading zero is lost, as in the source system
    write_csv(man, "manifests.csv")
    write_csv(port["terminal_events"], "terminal_events.csv")
    g = port["gate"].drop(columns=[c for c in port["gate"].columns if c.startswith("x_")])
    write_csv(g, "gate_transactions.csv")
    write_csv(port["weighbridge"], "weighbridge.csv")
    risk = []
    for country, goods, level in [("EC", "fresh fruit", "high"), ("CO", "fresh fruit", "high"), ("CR", "fresh fruit", "high"),
                                  ("PE", "fresh fruit", "medium"), ("DO", "fresh fruit", "high"), ("SR", "frozen fish", "medium"),
                                  ("EC", "frozen fish", "high"), ("BR", "any", "medium"), ("UY", "frozen meat", "low"),
                                  ("CI", "cocoa", "medium"), ("GH", "cocoa", "medium"), ("TG", "any", "medium"),
                                  ("CN", "any", "low"), ("SG", "any", "low"), ("ES", "any", "low"), ("ZA", "fresh fruit", "medium"),
                                  ("CL", "fresh fruit", "medium"), ("CO", "coffee", "medium"), ("EC", "cut flowers", "medium")]:
        risk.append(dict(origin_country=country, goods_category=goods, risk_level=level))
    write_csv(pd.DataFrame(risk), "risk_profiles.csv")

    # ------------------------------------------------------------- work
    write_roster_xlsx(OUT / "roster_planned.xlsx", w, work["planned"])
    write_csv(work["changes"].drop(columns=["_pid"]), "roster_changes.csv")
    write_csv(work["badges"], "badge_access.csv")
    write_csv(work["forklift"], "forklift_telematics.csv")
    write_csv(work["tasks"], "warehouse_tasks.csv")

    # ------------------------------------------------------------- money
    write_csv(money["bank_a"], "bank_a_transactions.csv")
    write_csv(money["bank_b"], "bank_b_transactions.csv", sep=";")

    # ------------------------------------------------------------- messages
    (OUT / "messages").mkdir(exist_ok=True)
    for name, text in files.items():
        (OUT / "messages" / name).write_text(text, encoding="utf-8")
    write_csv(chat_contacts, "messages/device_contacts.csv")

    # ------------------------------------------------------------- ground truth (not served by the site)
    truth = json.loads(json.dumps(s.truth, default=str))
    (ROOT / "generator" / "ground_truth.json").write_text(json.dumps(truth, indent=2, ensure_ascii=False))

    sizes = sorted(((p.stat().st_size, p.relative_to(OUT)) for p in OUT.rglob("*") if p.is_file()), reverse=True)
    total = sum(x for x, _ in sizes)
    for sz, p in sizes:
        print(f"{sz / 1e6:7.2f} MB  {p}")
    print(f"{total / 1e6:7.2f} MB  total, built in {_time.time() - t0:.1f}s")
    return w, s


def _write_provider_c(df, path):
    from openpyxl import Workbook
    from openpyxl.styles import Font

    wb = Workbook()
    ws = wb.active
    ws.title = "Verkeersgegevens"
    ws["A1"] = "Historische verkeersgegevens"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = "Aanbieder C - afdeling Bijzondere Verzoeken"
    ws["A3"] = f"Aangemaakt: 03-06-2026  Aantal regels: {len(df)}"
    ws.append([])
    ws.append(["Doelnummer", "Datum", "Tijd", "Richting", "Andere partij", "Duur (sec)", "Soort", "Celid", "IMEI"])
    for c in ws[5]:
        c.font = Font(bold=True)
    for r in df.itertuples():
        other = r.b_number if r.direction == "out" else r.a_number
        ws.append([
            "0" + r.target[3:], r.start_local.strftime("%d-%m-%Y"), r.start_local.strftime("%H:%M:%S"),
            "uitgaand" if r.direction == "out" else "inkomend", int(other[3:]) if other else None,  # stored as a number: the zero is gone
            int(r.duration_s), {"voice": "spraak", "sms": "sms", "data": "data"}[r.event_type], int(r.cell_id), r.imei,
        ])
    ws.append([])
    ws.append(["Einde rapport"])
    wb.save(path)
