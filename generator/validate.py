"""Checks on the generated data: identifiers are fictional and well-formed, and every storyline
can be recovered from the exported files alone (not from the simulation's internals).

Run:  python -m generator.validate
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

from .common import iso6346_check, luhn_digit

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "docs" / "data"
TRUTH = json.loads((ROOT / "generator" / "ground_truth.json").read_text())

failures = []


def check(cond, msg):
    print(("  ok    " if cond else "  FAIL  ") + msg)
    if not cond:
        failures.append(msg)


def main():
    print("Identifiers")
    veh = pd.read_csv(D / "vehicle_register.csv")
    check(veh.plate.str.contains(r"[AEIOUQ]").all(), "every plate contains a vowel or Q (never a real Dutch plate)")
    check(veh.plate.is_unique, "plates are unique")
    subs = pd.read_csv(D / "subscriptions.csv", dtype=str)
    check(subs.msisdn.str.match(r"^\+3160\d{7}$").all(), "every number is in the fictional +31 60 range")
    hs = pd.read_csv(D / "handset_history.csv", dtype=str)
    check(hs.imei.map(lambda x: luhn_digit(x[:-1]) == x[-1]).all(), "every IMEI has a valid Luhn digit")
    check(hs.imei.str.startswith("99").all(), "every IMEI uses a fictional type allocation code")
    man = pd.read_csv(D / "manifests.csv", dtype={"hs_code": str})
    check(man.container.map(lambda c: iso6346_check(c[:10]) == c[10]).all(), "every container number has a valid check digit")
    check(man.container.is_unique, "container numbers are unique in the manifests")

    print("Storyline 1: the reefer route")
    ev = pd.read_csv(D / "terminal_events.csv", parse_dates=["timestamp", "logged_at"])
    staff = pd.read_csv(D / "staff_register.csv")
    night = ev[(ev.event == "stack move") & ev.work_order.isna() & (ev.timestamp.dt.hour.between(0, 4))]
    found = set(night.container)
    check(set(TRUTH["contaminated_containers"]) <= found, "night moves without a work order cover all contaminated containers")
    badges = night.operator_badge.unique()
    drv_badge = staff.loc[staff.person_id == TRUTH["cast"]["DRV"], "badge_id"].iloc[0]
    check(list(badges) == [drv_badge], "those moves were all made by one badge, the driver's")
    ch = pd.read_csv(D / "roster_changes.csv", parse_dates=["date", "requested_at"])
    drv_pno = staff.loc[staff.person_id == TRUTH["cast"]["DRV"], "personnel_no"].iloc[0]
    late = ch[(ch.personnel_no == drv_pno) & (ch.new_shift == "N") & (ch.requested_at.dt.date == ch.date.dt.date)]
    check(set(late.date.dt.strftime("%Y-%m-%d")) == set(TRUTH["shipment_dates"]), "the driver switched to nights on the day itself, on all six dates")
    rh = staff.loc[staff.person_id == TRUTH["cast"]["RH_SWAP"], "personnel_no"].iloc[0]
    check((ch.personnel_no == rh).sum() > (ch.personnel_no == drv_pno).sum(), "a red herring changes shifts more often than the driver")

    print("Storyline 4: the convoy")
    anpr = pd.read_csv(D / "anpr_reads.csv", parse_dates=["timestamp"])
    lead = TRUTH["lead_car"].replace("-", "")
    a = anpr[anpr.plate_read == lead]
    b = anpr[anpr.timestamp.dt.hour.between(0, 4)]
    m = a.merge(b, on="camera_id", suffixes=("_l", "_o"))
    m = m[(m.plate_read_o != lead) & ((m.timestamp_o - m.timestamp_l).dt.total_seconds().abs() <= 120)]
    m["night"] = (m.timestamp_l - pd.Timedelta(hours=12)).dt.date
    pairs = m.groupby("plate_read_o").agg(nights=("night", "nunique"), cams=("camera_id", "count")).sort_values("nights", ascending=False)
    vans = {v.replace("-", "") for k, v in TRUTH["rental_vans"].items() if k >= "2026-03-01" and k < "2026-04-21"}
    top = set(pairs[pairs.cams >= 4].index)
    check(vans <= top, f"every van seen in convoy with the lead car ({len(vans)} vans)")
    rent = pd.read_csv(D / "vehicle_rentals.csv")
    check(rent[rent.plate.isin(TRUTH["rental_vans"].values())].shape[0] >= 7, "the vans appear in the rental records")
    cam07 = anpr[anpr.camera_id == "CAM07"]
    check(len(cam07) > 1000, "drifting camera CAM07 has data")
    dst = anpr[(anpr.plate_read == lead) & (anpr.timestamp.dt.date == pd.Timestamp("2026-03-29").date())]
    check(len(dst) >= 6, "the lead car drives on the night of the clock change")

    print("Storyline 3: the phone swap")
    pre = TRUTH["prepaid"]
    s = subs.set_index("msisdn")
    imsis = [s.loc[n, "imsi"] for n in pre]
    shared = 0
    for i in range(len(imsis) - 1):
        e1 = set(hs.loc[hs.imsi == imsis[i], "imei"])
        e2 = set(hs.loc[hs.imsi == imsis[i + 1], "imei"])
        shared += bool(e1 & e2)
    check(shared == 2, "two of the three swaps can be linked through a shared IMEI (the third only by contacts)")
    dump = pd.read_csv(D / "cell_dump_vct.csv", dtype=str)
    check(dump.msisdn.isin(pre).any(), "an organiser's prepaid number appears in the cell dumps")

    print("Storyline 5: the front company")
    bank = pd.read_csv(D / "bank_a_transactions.csv", parse_dates=["timestamp"])
    dep = bank[(bank.to_iban == TRUTH["front_iban"]) & (bank.channel == "cash deposit")]
    check(dep.amount_eur.between(9000, 9999).all() and len(dep) >= 18, f"{len(dep)} cash deposits on the front account, all just under 10,000")
    reg = pd.read_csv(D / "company_register.csv", dtype=str)
    hh = reg[reg.address_id == reg.loc[reg.register_number == TRUTH["front_company"], "address_id"].iloc[0]]
    check(len(hh) >= 25, f"the front's address hosts many companies ({len(hh)}), a red herring for 'shared address'")
    bb = pd.read_csv(D / "bank_b_transactions.csv", sep=";", dtype=str)
    check(bb.Bedrag.str.contains(",").all(), "bank B amounts use a decimal comma")

    print("Storyline 2 and 6: warehouse and stash")
    fl = pd.read_csv(D / "forklift_telematics.csv", parse_dates=["timestamp"])
    tasks = pd.read_csv(D / "warehouse_tasks.csv")
    h = fl[(fl.event == "drop") & fl.zone.isin(["H-19", "H-20"]) & fl.timestamp.dt.hour.between(0, 5)]
    whs_badge = staff.loc[staff.person_id == TRUTH["cast"]["WHS"], "badge_id"].iloc[0]
    check((h.operator_badge == whs_badge).sum() >= 8, "night drops in H-19/H-20 by the warehouse worker's badge")
    gps = pd.read_csv(D / "gps_tracker.csv", parse_dates=["timestamp_utc"])
    addr = pd.read_csv(D / "addresses.csv").set_index("address_id")
    st = addr.loc[TRUTH["stash_address"]]
    near = gps[((gps.lat - st.lat).abs() < 0.0008) & ((gps.lon - st.lon).abs() < 0.0013)]
    check(near.device_id.nunique() >= 2, "two trackers stop at the storage unit")
    inst = pd.read_csv(D / "tracker_installations.csv")
    g3 = gps[(gps.device_id == "GT-3305") & (gps.timestamp_utc > "2026-04-23")]
    check(len(g3) > 50, "GT-3305 sends data after its recorded removal (it was moved to a van)")

    print("Messages")
    txt = (D / "messages" / "device_01_kwik.txt").read_text()
    check(len(re.findall(r"[A-Z]{4}[\s-]?\d{6}\s?\d", txt, flags=re.I)) >= 3, "container numbers can be pulled from the chat with a regex")
    js = json.loads((D / "messages" / "device_02_relay.json").read_text())
    check(len(js["messages"]) > 300, f"device 2 has {len(js['messages'])} messages")

    print()
    if failures:
        print(f"{len(failures)} check(s) failed")
        sys.exit(1)
    print("all checks passed")


if __name__ == "__main__":
    main()
