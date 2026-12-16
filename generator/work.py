"""Work: planned rosters, roster changes, badge access, forklift telematics and warehouse tasks."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta

import numpy as np
import pandas as pd

from .common import daterange, rng_for
from .story import SHIPMENT_DATES, Story
from .world import World

SHIFT_TIMES = {"V": (6, 14), "L": (14, 22), "N": (22, 6), "K": (8, 17)}
ROTATION = ["V", "L", "N", "-", "V"]  # five-week cycle per team; the 5th is a second early week
TEAM_OFFSET = {"A": 0, "B": 1, "C": 2, "D": 3, "E": 4}
ROSTER_START = date(2025, 12, 29)  # Monday of ISO week 1, 2026
ROSTER_END = date(2026, 6, 29)


def planned_rosters(w: World, rng):
    staff = w.workers[w.workers.employer.isin(["VCT", "W2"])].copy()
    rows = []
    for wk in staff.itertuples():
        # leave: two random weeks per half year
        leave_weeks = set(rng.choice(range(26), 2, replace=False))
        for d in daterange(ROSTER_START, ROSTER_END):
            week = (d - ROSTER_START).days // 7
            dow = d.weekday()
            if week in leave_weeks:
                code = "VL" if dow < 5 else "-"
            elif wk.shift_pattern == "office":
                code = "K" if dow < 5 else "-"
            elif wk.shift_pattern == "two-shift":
                code = ("V" if (week + TEAM_OFFSET[wk.team]) % 2 == 0 else "L") if dow < 5 else "-"
            else:
                code = ROTATION[(week + TEAM_OFFSET[wk.team]) % 5]
                if dow >= 5:
                    code = "-"
                    if rng.random() < 0.22:
                        code = str(rng.choice(["V", "L", "N"]))
            rows.append(dict(person_id=wk.person_id, personnel_no=wk.personnel_no, employer=wk.employer, date=d, planned=code))
    return pd.DataFrame(rows)


def roster_changes(w: World, s: Story, planned: pd.DataFrame, rng):
    shift_leads = w.workers[(w.workers.role.isin(["shift leader", "team leader"]))]
    lead_of = {e: g.personnel_no.tolist() for e, g in shift_leads.groupby("employer")}
    drv_lead = w.workers.loc[w.workers.person_id == s.cast["SHIFTLEAD"], "personnel_no"].iloc[0]
    pl = planned.set_index(["person_id", "date"]).planned
    rows = []
    reasons_normal = ["ruil met collega", "persoonlijke omstandigheden", "afspraak arts", "extra dienst",
                      "verzoek planning", "familie", "opleiding"]

    def add(pid, d, new, req, reason, approver):
        old = pl.get((pid, d))
        if old is None or old == new:
            return
        pno, emp = planned.loc[(planned.person_id == pid)].iloc[0][["personnel_no", "employer"]]
        rows.append(dict(personnel_no=pno, employer=emp, date=d, old_shift=old, new_shift=new,
                         requested_at=req.replace(microsecond=0), approved_by=approver, reason=reason, _pid=pid))

    staff = w.workers[w.workers.employer.isin(["VCT", "W2"])]
    cast_ids = {s.cast["DRV"], s.cast["WHS"], s.cast["RH_SWAP"]}
    for wk in staff.itertuples():
        if wk.person_id in cast_ids:
            continue
        n = int(rng.poisson(2.2))
        for _ in range(n):
            d = ROSTER_START + timedelta(days=int(rng.integers(0, (ROSTER_END - ROSTER_START).days)))
            if rng.random() < 0.3:   # sickness: same day
                new, reason = "ZK", "ziek gemeld"
                req = datetime.combine(d, time(5, 0)) - timedelta(minutes=float(rng.uniform(10, 300)))
            else:
                new = str(rng.choice(["V", "L", "N", "-"]))
                reason = str(rng.choice(reasons_normal))
                req = datetime.combine(d, time(9, 0)) - timedelta(days=float(rng.uniform(1, 21)), minutes=float(rng.uniform(0, 600)))
            add(wk.person_id, d, new, req, reason, str(rng.choice(lead_of[wk.employer])))
    # the driver: switches to night on the evening of each discharge day, asked that same afternoon
    for d in SHIPMENT_DATES:
        req = datetime.combine(d, time(13, int(rng.integers(5, 55))))
        if pl.get((s.cast["DRV"], d)) == "N":
            # already on nights: nothing to change, but he swaps the day before to make sure he is free
            continue
        add(s.cast["DRV"], d, "N", req, str(rng.choice(["ruil met collega", "persoonlijke omstandigheden"])), drv_lead)
    # some ordinary changes for the driver too
    for _ in range(3):
        d = ROSTER_START + timedelta(days=int(rng.integers(0, 170)))
        if d in SHIPMENT_DATES:
            continue
        add(s.cast["DRV"], d, str(rng.choice(["V", "-"])), datetime.combine(d, time(8)) - timedelta(days=5),
            "afspraak arts", drv_lead)
    # the warehouse worker: night shift the evening after each discharge day (when the boxes reach W2)
    w2_leads = lead_of["W2"]
    for d in SHIPMENT_DATES:
        d1 = d + timedelta(days=1)
        req = datetime.combine(d1, time(15, int(rng.integers(0, 50))))
        add(s.cast["WHS"], d1, "N", req, str(rng.choice(["extra uren", "ruil met collega"])), w2_leads[0])
    # red herring: a driver with childcare issues who swaps very often, also to nights
    for _ in range(34):
        d = ROSTER_START + timedelta(days=int(rng.integers(0, 180)))
        if rng.random() < 0.35:
            req = datetime.combine(d, time(int(rng.integers(7, 15)), int(rng.integers(0, 60))))
        else:
            req = datetime.combine(d, time(10)) - timedelta(days=float(rng.uniform(1, 4)))
        add(s.cast["RH_SWAP"], d, str(rng.choice(["N", "N", "L", "-"])), req,
            str(rng.choice(["kinderopvang", "kinderopvang", "ruil met collega"])), str(rng.choice(lead_of["VCT"])))
    ch = pd.DataFrame(rows).sort_values(["date", "requested_at"])
    ch = ch.drop_duplicates(["personnel_no", "date"], keep="last").reset_index(drop=True)
    # nobody works an early shift straight after a night: the planner frees the next day as well
    changed = set(zip(ch._pid, ch.date))
    for pid, d, req, appr in ch.loc[ch.new_shift == "N", ["_pid", "date", "requested_at", "approved_by"]].itertuples(index=False):
        nxt = d + timedelta(days=1)
        if pl.get((pid, nxt)) == "V" and (pid, nxt) not in changed:
            add(pid, nxt, "-", req, "rust na nachtdienst", appr)
    ch = pd.DataFrame(rows).sort_values(["date", "requested_at"])
    ch = ch.drop_duplicates(["personnel_no", "date"], keep="last").reset_index(drop=True)
    return ch


def actual_rosters(planned, changes):
    act = planned.copy()
    key = changes.set_index(["_pid", "date"]).new_shift
    idx = pd.MultiIndex.from_frame(act[["person_id", "date"]])
    act["actual"] = pd.Series(key.reindex(idx).to_numpy(), index=act.index).fillna(act.planned)
    return act


def write_roster_xlsx(path, w: World, planned: pd.DataFrame):
    """A planner's workbook: one sheet per week, workers as rows, days as columns."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font

    wb = Workbook()
    wb.remove(wb.active)
    staff = w.workers.set_index("person_id")
    names = w.persons.set_index("person_id")
    piv = planned.pivot(index="person_id", columns="date", values="planned")
    days_nl = ["ma", "di", "wo", "do", "vr", "za", "zo"]
    weeks = sorted({(d - ROSTER_START).days // 7 for d in planned.date})
    for wk in weeks:
        start = ROSTER_START + timedelta(days=7 * wk)
        ws = wb.create_sheet(f"Week {wk + 1:02d}")
        ws["A1"] = f"Dienstrooster week {wk + 1} ({start:%d-%m-%Y} t/m {start + timedelta(days=6):%d-%m-%Y})"
        ws["A1"].font = Font(bold=True, size=13)
        ws.merge_cells("A1:K1")
        ws["A2"] = "Codes: V = vroeg 06-14, L = laat 14-22, N = nacht 22-06, K = kantoor, VL = verlof, ZK = ziek, - = vrij"
        ws.merge_cells("A2:K2")
        hdr = ["Personeelsnr", "Naam", "Afdeling", "Functie"] + [f"{days_nl[i]} {start + timedelta(days=i):%d-%m}" for i in range(7)]
        ws.append([])
        ws.append(hdr)
        for c in ws[4]:
            c.font = Font(bold=True)
            c.alignment = Alignment(horizontal="center")
        order = staff.loc[piv.index].sort_values(["employer", "role", "personnel_no"]).index
        for pid in order:
            st = staff.loc[pid]
            n = names.loc[pid]
            row = [st.personnel_no, f"{n.last_name}, {n.first_name}", st.employer + (f" team {st.team}" if st.shift_pattern != "office" else ""),
                   st.role] + [piv.at[pid, start + timedelta(days=i)] if (start + timedelta(days=i)) in piv.columns else None for i in range(7)]
            ws.append(row)
        ws.column_dimensions["B"].width = 26
        ws.column_dimensions["D"].width = 24
    wb.save(path)


# --------------------------------------------------------------------------- badges
def shift_window(d: date, code: str):
    if code not in SHIFT_TIMES:
        return None
    a, b = SHIFT_TIMES[code]
    start = datetime.combine(d, time(a))
    end = datetime.combine(d + timedelta(days=1 if b < a else 0), time(b))
    return start, end


def badges(w: World, s: Story, actual: pd.DataFrame, rng, start=date(2026, 3, 1), end=date(2026, 6, 1)):
    rows = []
    staff = w.workers.set_index("person_id")
    quay_roles = {"straddle carrier driver", "crane operator", "lasher", "shift leader"}
    act = actual[(actual.date >= start) & (actual.date < end)]
    op_nights = {o["date"]: o for o in s.ops if o["kind"] == "rip"}
    for r in act.itertuples():
        win = shift_window(r.date, r.actual)
        if win is None:
            continue
        st = staff.loc[r.person_id]
        badge = st.badge_id
        a, b = win
        site = "VCT" if st.employer == "VCT" else "W2"
        t_in = a - timedelta(minutes=float(rng.uniform(4, 25)))
        if rng.random() < 0.006:
            rows.append(dict(badge_id=badge, reader=f"{site}-GATE-IN" if site == "VCT" else "W2-DOOR-IN",
                             timestamp=t_in - timedelta(seconds=40), result="denied"))
        if rng.random() > 0.02:  # sometimes walks in behind a colleague
            rows.append(dict(badge_id=badge, reader=f"{site}-GATE-IN" if site == "VCT" else "W2-DOOR-IN", timestamp=t_in, result="granted"))
        if site == "VCT" and st.role in quay_roles:
            rows.append(dict(badge_id=badge, reader="VCT-QUAY", timestamp=t_in + timedelta(minutes=float(rng.uniform(5, 15))), result="granted"))
        if site == "VCT" and st.role == "planner":
            rows.append(dict(badge_id=badge, reader="VCT-OFFICE", timestamp=t_in + timedelta(minutes=float(rng.uniform(2, 6))), result="granted"))
        if site == "VCT" and st.role == "technician" and rng.random() < 0.5:
            rows.append(dict(badge_id=badge, reader="VCT-REEFER-GATE", timestamp=a + (b - a) * float(rng.uniform(0.1, 0.9)), result="granted"))
        if site == "W2" and rng.random() < 0.6:
            rows.append(dict(badge_id=badge, reader="W2-DOCK", timestamp=a + (b - a) * float(rng.uniform(0.05, 0.5)), result="granted"))
        # storyline: the driver opens the reefer block gate during the operation
        if r.person_id == s.cast["DRV"] and r.date in op_nights:
            o = op_nights[r.date]
            rows.append(dict(badge_id=badge, reader="VCT-REEFER-GATE", timestamp=o["start"] - timedelta(minutes=float(rng.uniform(3, 12))), result="granted"))
            rows.append(dict(badge_id=badge, reader="VCT-REEFER-GATE", timestamp=o["end"] + timedelta(minutes=float(rng.uniform(2, 8))), result="granted"))
        if r.person_id == s.cast["RH_NIGHT"] and r.actual == "N" and rng.random() < 0.3:
            rows.append(dict(badge_id=badge, reader="VCT-REEFER-GATE", timestamp=a + timedelta(hours=float(rng.uniform(2, 6))), result="granted"))
        if rng.random() > 0.04:  # forgetting to swipe out
            rows.append(dict(badge_id=badge, reader=f"{site}-GATE-OUT" if site == "VCT" else "W2-DOOR-OUT",
                             timestamp=b + timedelta(minutes=float(rng.uniform(2, 20))), result="granted"))
    df = pd.DataFrame(rows)
    df["timestamp"] = pd.to_datetime(df.timestamp).dt.floor("s")
    return df.sort_values("timestamp").reset_index(drop=True)


# --------------------------------------------------------------------------- forklifts in W2
RACKS = [f"{a}-{n:02d}" for a in "ABCDEFGH" for n in range(1, 21)]
RARE = {"H-19", "H-20"}
DOCKS_IN = ["D1", "D2", "D3", "D4"]
DOCKS_OUT = ["D5", "D6", "D7", "D8"]
STAGING = ["S1", "S2", "S3", "S4"]


def forklifts(w: World, s: Story, actual: pd.DataFrame, rng, start=date(2026, 4, 1), end=date(2026, 6, 1)):
    staff = w.workers.set_index("person_id")
    ops = actual[(actual.employer == "W2") & (actual.date >= start) & (actual.date < end)]
    ops = ops[ops.person_id.isin(w.workers[(w.workers.employer == "W2") & (w.workers.role == "reach truck operator")].person_id)]
    racks_common = [r for r in RACKS if r not in RARE]
    ev, tasks = [], []
    tid = 900_000
    whs_nights = {d + timedelta(days=1) for d in SHIPMENT_DATES}
    for (d, code), g in ops.groupby(["date", "actual"]):
        win = shift_window(d, code)
        if win is None:
            continue
        a, b = win
        trucks = list(rng.permutation([f"FL{i:02d}" for i in range(1, 21)]))
        for r in g.itertuples():
            badge = staff.loc[r.person_id].badge_id
            truck = trucks.pop()
            login_badge = badge if rng.random() > 0.03 else "B000000"
            t = a + timedelta(minutes=float(rng.uniform(5, 20)))
            ev.append(dict(truck_id=truck, operator_badge=login_badge, timestamp=t, event="login", zone="CHARGE", load_kg=0))
            zone = "CHARGE"
            rate = 0.45 if code == "N" else 1.0
            special_done = False
            while True:
                t += timedelta(minutes=float(rng.exponential(9 / rate)))
                if t > b - timedelta(minutes=20):
                    break
                # storyline: in the small hours, pallets from dock D3 to the rarely used H-19/H-20
                if (r.person_id == s.cast["WHS"] and d in whs_nights and not special_done and t.hour >= 1 and t.hour < 4):
                    special_done = True
                    for k in range(int(rng.integers(4, 7))):
                        frm, to = "D3", str(rng.choice(sorted(RARE)))
                        load = int(rng.integers(650, 900))
                        for e, z, l in (("move", frm, 0), ("lift", frm, load), ("move", to, load), ("drop", to, 0)):
                            t += timedelta(seconds=float(rng.uniform(40, 140)))
                            ev.append(dict(truck_id=truck, operator_badge=login_badge, timestamp=t, event=e, zone=z, load_kg=l))
                        zone = to
                    continue
                kind = rng.choice(["put-away", "replenishment", "to staging", "loading"], p=[0.35, 0.25, 0.25, 0.15])
                if kind == "put-away":
                    frm, to = str(rng.choice(DOCKS_IN)), str(rng.choice(racks_common if rng.random() > 0.003 else sorted(RARE)))
                elif kind == "replenishment":
                    frm, to = str(rng.choice(racks_common)), str(rng.choice(racks_common))
                elif kind == "to staging":
                    frm, to = str(rng.choice(racks_common)), str(rng.choice(STAGING))
                else:
                    frm, to = str(rng.choice(STAGING)), str(rng.choice(DOCKS_OUT))
                load = int(rng.integers(150, 1000))
                tid += 1
                t0 = t
                for e, z, l in (("move", frm, 0), ("lift", frm, load), ("move", to, load), ("drop", to, 0)):
                    t += timedelta(seconds=float(rng.uniform(30, 150)))
                    ev.append(dict(truck_id=truck, operator_badge=login_badge, timestamp=t, event=e, zone=z, load_kg=l))
                    if e == "move" and rng.random() < 0.004:
                        ev.append(dict(truck_id=truck, operator_badge=login_badge, timestamp=t + timedelta(seconds=3), event="impact", zone=z, load_kg=l))
                planned_t = t0 - timedelta(minutes=float(rng.uniform(0, 30)))
                tasks.append(dict(task_id=f"T{tid}", task_type=kind, from_location=frm, to_location=to,
                                  planned_time=planned_t, done_time=t, truck_id=truck, operator_badge=badge))
                zone = to
                if rng.random() < 0.15:
                    t += timedelta(minutes=float(rng.uniform(3, 15)))
                    ev.append(dict(truck_id=truck, operator_badge=login_badge, timestamp=t, event="idle", zone=zone, load_kg=0))
            ev.append(dict(truck_id=truck, operator_badge=login_badge, timestamp=b - timedelta(minutes=float(rng.uniform(2, 15))),
                           event="logout", zone="CHARGE", load_kg=0))
    ev = pd.DataFrame(ev)
    ev["timestamp"] = pd.to_datetime(ev.timestamp).dt.floor("s")
    tasks = pd.DataFrame(tasks)
    for c in ("planned_time", "done_time"):
        tasks[c] = pd.to_datetime(tasks[c]).dt.floor("s")
    return ev.sort_values(["timestamp", "truck_id"]).reset_index(drop=True), tasks.sort_values("planned_time").reset_index(drop=True)


def build_work(w: World, s: Story):
    rng = rng_for("work")
    planned = planned_rosters(w, rng)
    # storyline people must not already be planned on nights when the change happens
    for pid, days in ((s.cast["DRV"], SHIPMENT_DATES), (s.cast["WHS"], [d + timedelta(days=1) for d in SHIPMENT_DATES])):
        m = (planned.person_id == pid) & planned.date.isin(days) & (planned.planned.isin(["N", "VL"]))
        planned.loc[m, "planned"] = "L"
    changes = roster_changes(w, s, planned, rng)
    actual = actual_rosters(planned, changes)
    b = badges(w, s, actual, rng)
    fl, tasks = forklifts(w, s, actual, rng)
    s.truth["drv_nights"] = sorted(str(d) for d in changes.loc[changes._pid == s.cast["DRV"], "date"])
    return dict(planned=planned, changes=changes, actual=actual, badges=b, forklift=fl, tasks=tasks)
