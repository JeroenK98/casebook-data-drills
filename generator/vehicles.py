"""Vehicles: trips over the road network, which produce ANPR reads, GPS tracks and rentals.

Trips are simulated in UTC so that elapsed time is correct across the clock change on
29 March; exports convert to local time where the source system would.
"""
from __future__ import annotations

from datetime import date, datetime, time, timedelta

import numpy as np
import pandas as pd

from .common import (CAMERA_POS, CAMERAS, NODES, ROADS, ZONES, bearing_deg, daterange, haversine_km, jitter,
                     local_to_utc, route, rng_for, utc_to_local)
from .story import SHIPMENT_DATES, Story
from .world import World

ANPR_START, ANPR_END = date(2026, 3, 1), date(2026, 4, 21)
TRACK_END = date(2026, 6, 1)

CAM_ON_EDGE = {}
for cid, a, b, f, name in CAMERAS:
    CAM_ON_EDGE.setdefault((a, b), []).append((f, cid))


def compass(bearing):
    return ["N", "NE", "E", "SE", "S", "SW", "W", "NW"][int(((bearing + 22.5) % 360) // 45)]


class Driver:
    """Turns a planned trip into a timed sequence of points and camera passages."""

    def __init__(self, rng):
        self.rng = rng

    def drive(self, plate, t0_utc, start_pt, nodes, end_pt, partial=None, speed_factor=None):
        rng = self.rng
        sf = speed_factor or float(rng.uniform(0.85, 1.15))
        pts = [(t0_utc, start_pt[0], start_pt[1])]
        passes = []
        t = t0_utc
        # leg to the first node
        lat, lon = NODES[nodes[0]]
        km = float(haversine_km(start_pt[0], start_pt[1], lat, lon)) * 1.3
        t += timedelta(minutes=km / 0.5 / sf + 0.5)
        pts.append((t, lat, lon))
        for a, b in zip(nodes[:-1], nodes[1:]):
            e = ROADS.edges[a, b]
            dur = e["minutes"] / sf * float(rng.uniform(0.95, 1.1))
            for f, cid in CAM_ON_EDGE.get((a, b), []):
                passes.append((t + timedelta(minutes=dur * f), cid, a, b))
            for f, cid in CAM_ON_EDGE.get((b, a), []):
                passes.append((t + timedelta(minutes=dur * (1 - f)), cid, a, b))
            t += timedelta(minutes=dur)
            pts.append((t, *NODES[b]))
        if partial:
            # stop part-way along an edge: partial = (towards_node, fraction_of_edge_to_cover)
            a = nodes[-1]
            b, cover = partial
            e = ROADS.edges[a, b]
            dur = e["minutes"] / sf
            for f, cid in CAM_ON_EDGE.get((a, b), []):
                if f <= cover:
                    passes.append((t + timedelta(minutes=dur * f), cid, a, b))
            for f, cid in CAM_ON_EDGE.get((b, a), []):
                if 1 - f <= cover:
                    passes.append((t + timedelta(minutes=dur * (1 - f)), cid, a, b))
            la = NODES[a][0] + cover * (NODES[b][0] - NODES[a][0])
            lo = NODES[a][1] + cover * (NODES[b][1] - NODES[a][1])
            t += timedelta(minutes=dur * cover)
            pts.append((t, la, lo))
            end_pt = (la, lo)
        else:
            km = float(haversine_km(pts[-1][1], pts[-1][2], end_pt[0], end_pt[1])) * 1.3
            t += timedelta(minutes=km / 0.5 / sf + 0.5)
            pts.append((t, end_pt[0], end_pt[1]))
        return dict(plate=plate, start=t0_utc, end=t, points=pts, passes=passes, end_pt=end_pt)


def build_vehicles(w: World, s: Story, actual_roster: pd.DataFrame):
    rng = rng_for("vehicles")
    drv = Driver(rng)
    addr = w.addresses.set_index("address_id")
    persons = w.persons.set_index("person_id")
    workers = w.workers.set_index("person_id")
    work_node = {"VCT": "G_VCT", "W2": "G_DISTRI", "W1": "G_DISTRI", "W3": "G_DISTRI", "FRUIT": "G_FRUIT"}
    work_pt = {"VCT": (52.168, 3.095), "W1": (52.106, 3.118), "W2": (52.110, 3.135), "W3": (52.114, 3.150), "FRUIT": (52.134, 3.088)}
    dest_zones = ["CENTRE", "CENTRE", "NORTH", "SOUTH", "WEST", "OOSTMEER", "KREEK", "SLIKKEN"]
    act = actual_roster.set_index(["person_id", "date"]).actual

    def home_of(pid):
        a = addr.loc[persons.loc[pid].address_id]
        return (a.lat, a.lon), a.node

    trips = []

    def go(plate, t_local, frm, frm_node, to, to_node, partial=None, sf=None):
        t_utc = local_to_utc(t_local)
        nodes = route(frm_node, to_node)
        tr = drv.drive(plate, t_utc, frm, nodes, to, partial=partial, speed_factor=sf)
        trips.append(tr)
        return tr

    tracked = {s.lead_car: (date(2026, 4, 8), TRACK_END), s.trk_car: (date(2026, 4, 1), TRACK_END)}
    rh_car = w.vehicles.loc[w.vehicles.keeper_id == s.cast["RH_NIGHT"], "plate"].iloc[0]
    tracked[rh_car] = (date(2026, 4, 1), datetime(2026, 4, 22, 3, 45))
    cast_ids = set(s.cast.values())
    special_plates = {s.lead_car, s.trk_car} | set(s.rental_vans.values())

    # ------------------------------------------------------------ ordinary traffic
    for v in w.vehicles.itertuples():
        if v.plate in special_plates:
            continue
        end = TRACK_END if v.plate in tracked else ANPR_END
        if v.keeper_type == "person":
            pid = v.keeper_id
            home, hnode = home_of(pid)
            # about half of the port workers come by car; the rest cycle or take the bus
            is_worker = pid in workers.index and (rng.random() < 0.5 or v.plate in tracked or pid in cast_ids)
            for d in daterange(ANPR_START, end):
                if is_worker:
                    code = act.get((pid, d))
                    emp = workers.loc[pid].employer
                    if code in ("V", "L", "N", "K"):
                        a, b = {"V": (6, 14), "L": (14, 22), "N": (22, 6), "K": (8, 17)}[code]
                        dep = datetime.combine(d, time(a)) - timedelta(minutes=float(rng.uniform(25, 50)))
                        wp = jitter(rng, *work_pt[emp], 60)
                        go(v.plate, dep, home, hnode, wp, work_node[emp])
                        back = datetime.combine(d + timedelta(days=1 if b < a else 0), time(b)) + timedelta(minutes=float(rng.uniform(5, 25)))
                        go(v.plate, back, wp, work_node[emp], home, hnode)
                        continue
                if rng.random() < (0.14 if v.plate not in tracked else 0.8):
                    z = ZONES[str(rng.choice(dest_zones))]
                    dl, dn = z.sample(rng)
                    dest = (float(dl[0]), float(dn[0]))
                    from .common import NODE_ZONE
                    dnode = NODE_ZONE[[k for k, zz in ZONES.items() if zz is z][0]]
                    dep = datetime.combine(d, time(int(rng.integers(7, 20)), int(rng.integers(0, 60))))
                    tr = go(v.plate, dep, home, hnode, dest, dnode)
                    back = utc_to_local(tr["end"]) + timedelta(minutes=float(rng.uniform(30, 240)))
                    go(v.plate, back, dest, dnode, home, hnode)
        else:
            # company vans and trucks: port runs on weekdays
            base = (52.21, 3.165)
            for d in daterange(ANPR_START, end):
                if d.weekday() >= 5 or rng.random() < 0.6:
                    continue
                t = datetime.combine(d, time(int(rng.integers(6, 10)), int(rng.integers(0, 60))))
                here, hnode = base, "G_SLIKKEN"
                for _ in range(int(rng.integers(1, 3))):
                    tgt = str(rng.choice(["G_VCT", "G_FRUIT", "G_DISTRI", "OOSTMEER", "KREEK", "CENTRE"]))
                    pt = jitter(rng, *NODES[tgt], 80)
                    tr = go(v.plate, t, here, hnode, pt, tgt)
                    here, hnode = pt, tgt
                    t = utc_to_local(tr["end"]) + timedelta(minutes=float(rng.uniform(20, 90)))
                go(v.plate, t, here, hnode, base, "G_SLIKKEN")

    # ------------------------------------------------------------ storyline traffic
    org_home, org_node = home_of(s.cast["ORG"])
    trk_home, trk_node = home_of(s.cast["TRK"])
    stash = addr.loc[s.stash_address]
    stash_pt = (stash.lat, stash.lon)
    rental = w.companies.loc[w.companies.key == "RENTAL"].iloc[0]
    rent_addr = addr.loc[rental.address_id]
    rent_pt, rent_node = (rent_addr.lat, rent_addr.lon), rent_addr.node
    hh = addr.loc[w.addresses.loc[w.addresses.zone == "HAVENHUIS", "address_id"].iloc[0]]
    hh_pt = (hh.lat, hh.lon)
    rentals = []
    op_by_date = {o["date"]: o for o in s.ops}

    # everyday life of the organiser's car and the trucker's car
    for d in daterange(ANPR_START, TRACK_END):
        if d.weekday() < 5 and rng.random() < 0.6:
            tr = go(s.lead_car, datetime.combine(d, time(int(rng.integers(9, 12)), int(rng.integers(0, 60)))),
                    org_home, org_node, jitter(rng, *hh_pt, 20), "R_WEST")
            go(s.lead_car, utc_to_local(tr["end"]) + timedelta(minutes=float(rng.uniform(40, 150))), tr["end_pt"], "R_WEST", org_home, org_node)
        elif rng.random() < 0.5:
            z = ZONES[str(rng.choice(["CENTRE", "OOSTMEER", "NORTH"]))]
            dl, dn = z.sample(rng)
            node = {"CENTRE": "CENTRE", "OOSTMEER": "OOSTMEER", "NORTH": "R_NORTH"}[[k for k, zz in ZONES.items() if zz is z][0]]
            tr = go(s.lead_car, datetime.combine(d, time(int(rng.integers(13, 19)), int(rng.integers(0, 60)))),
                    org_home, org_node, (float(dl[0]), float(dn[0])), node)
            go(s.lead_car, utc_to_local(tr["end"]) + timedelta(minutes=float(rng.uniform(40, 180))), tr["end_pt"], node, org_home, org_node)
        # trucker: weekly visit to the storage unit, Tuesday evening
        if d.weekday() == 1:
            tr = go(s.trk_car, datetime.combine(d, time(19, int(rng.integers(0, 50)))), trk_home, trk_node, jitter(rng, *stash_pt, 8), "G_SLIKKEN")
            go(s.trk_car, utc_to_local(tr["end"]) + timedelta(minutes=float(rng.uniform(25, 60))), tr["end_pt"], "G_SLIKKEN", trk_home, trk_node)
        elif rng.random() < 0.45:
            z = ZONES[str(rng.choice(["CENTRE", "SOUTH", "KREEK"]))]
            dl, dn = z.sample(rng)
            node = {"CENTRE": "CENTRE", "SOUTH": "R_SOUTH", "KREEK": "KREEK"}[[k for k, zz in ZONES.items() if zz is z][0]]
            tr = go(s.trk_car, datetime.combine(d, time(int(rng.integers(10, 18)), int(rng.integers(0, 60)))),
                    trk_home, trk_node, (float(dl[0]), float(dn[0])), node)
            go(s.trk_car, utc_to_local(tr["end"]) + timedelta(minutes=float(rng.uniform(30, 120))), tr["end_pt"], node, trk_home, trk_node)

    # the operations: rent a van the afternoon before, drive in convoy at night, return the van next day
    for d, van in s.rental_vans.items():
        o = op_by_date[d]
        out_t = datetime.combine(d, time(16, int(rng.integers(0, 50))))
        back_t = datetime.combine(d + timedelta(days=1), time(int(rng.integers(13, 17)), int(rng.integers(0, 60))))
        rentals.append(dict(plate=van, renter_person_id=s.cast["TRK"], out=out_t, returned=back_t, branch="Veldhaven Centrum"))
        if d < ANPR_START:
            continue
        # the trucker drives his own car to the rental office and takes the van home
        tr = go(s.trk_car, out_t - timedelta(minutes=25), trk_home, trk_node, jitter(rng, *rent_pt, 10), rent_node)
        go(van, out_t + timedelta(minutes=10), rent_pt, rent_node, jitter(rng, *trk_home, 15), trk_node)
        # convoy: lead car from Kreek, van from Zuid, meeting at the south ring
        st = o["start"] - timedelta(minutes=42)
        tl = go(s.lead_car, st, org_home, org_node, NODES["R_SOUTH"], "R_SOUTH")
        meet_local = utc_to_local(tl["end"])
        go(van, meet_local - timedelta(minutes=8), jitter(rng, *trk_home, 15), trk_node, NODES["R_SOUTH"], "R_SOUTH")
        sf = float(rng.uniform(0.9, 1.0))
        lead = go(s.lead_car, meet_local + timedelta(minutes=1), NODES["R_SOUTH"], "R_SOUTH", None, "J_PORT", partial=("G_VCT", 0.7), sf=sf)
        gap = float(rng.uniform(25, 80))
        vant = go(van, meet_local + timedelta(minutes=1, seconds=gap), NODES["R_SOUTH"], "R_SOUTH", None, "J_PORT", partial=("G_VCT", 0.7), sf=sf)
        # they wait at the fence until the work is done
        leave = utc_to_local(local_to_utc(o["end"]) if o["kind"] == "rip" else vant["end"] + timedelta(minutes=12))
        if o["kind"] == "recon":
            leave = utc_to_local(vant["end"]) + timedelta(minutes=14)
        go(van, leave + timedelta(minutes=2), vant["end_pt"], "J_PORT", jitter(rng, *stash_pt, 8), "G_SLIKKEN")
        go(s.lead_car, leave, lead["end_pt"], "J_PORT", org_home, org_node)
        # van leaves the stash and goes back to the trucker's home, then to the rental office in the afternoon
        last = [t for t in trips if t["plate"] == van][-1]
        go(van, utc_to_local(last["end"]) + timedelta(minutes=float(rng.uniform(25, 45))), last["end_pt"], "G_SLIKKEN", trk_home, trk_node)
        go(van, back_t - timedelta(minutes=20), trk_home, trk_node, rent_pt, rent_node)
        go(s.trk_car, back_t + timedelta(minutes=5), rent_pt, rent_node, trk_home, trk_node)
    # other customers rent the same vans on other days
    renters = w.persons[w.persons.date_of_birth < date(2002, 1, 1)].person_id.to_numpy()
    for van in s.rental_vans.values():
        busy = [(r["out"], r["returned"]) for r in rentals if r["plate"] == van]
        for _ in range(int(rng.integers(8, 16))):
            o = datetime.combine(date(2026, 1, 1) + timedelta(days=int(rng.integers(0, 175))), time(int(rng.integers(8, 17)), int(rng.integers(0, 60))))
            r_ = o + timedelta(hours=float(rng.uniform(4, 72)))
            if any(not (r_ < a - timedelta(hours=12) or o > b + timedelta(hours=12)) for a, b in busy):
                continue
            busy.append((o, r_))
            rentals.append(dict(plate=van, renter_person_id=str(rng.choice(renters)), out=o, returned=r_,
                                branch=str(rng.choice(["Veldhaven Centrum", "Veldhaven Centrum", "Oostmeer"]))))

    anpr = _anpr(rng, trips)
    gps = _gps(rng, trips, w, s, tracked, rh_car, rentals)
    rent = pd.DataFrame(rentals).sort_values("out").reset_index(drop=True)
    s.truth["tracker_rh_car"] = rh_car
    return dict(anpr=anpr, gps=gps, rentals=rent, trips=trips)


MISREAD = {"0": "O", "O": "0", "8": "B", "B": "8", "1": "I", "I": "1", "5": "S", "S": "5", "2": "Z", "Z": "2", "Q": "O", "D": "0"}


def _anpr(rng, trips):
    rows = []
    for tr in trips:
        for t, cid, a, b in tr["passes"]:
            loc = utc_to_local(t)
            if not (ANPR_START <= loc.date() < ANPR_END):
                continue
            if rng.random() < 0.07:  # not detected
                continue
            lat, lon, ea, eb, f, name = CAMERA_POS[cid]
            brg = float(bearing_deg(*NODES[a], *NODES[b]))
            plate = tr["plate"].replace("-", "")
            conf = float(np.clip(rng.normal(0.95, 0.03), 0.7, 0.999))
            if rng.random() < 0.035:
                chars = [i for i, c in enumerate(plate) if c in MISREAD]
                if chars:
                    i = int(rng.choice(chars))
                    plate = plate[:i] + MISREAD[plate[i]] + plate[i + 1:]
                    conf = float(rng.uniform(0.55, 0.85))
            lane = int(rng.integers(1, 3))
            rows.append(dict(camera_id=cid, timestamp=loc, plate_read=plate, confidence=round(conf, 3), lane=lane,
                             direction=compass(brg)))
            if rng.random() < 0.02:  # read twice by the camera of the adjacent lane
                rows.append(dict(camera_id=cid, timestamp=loc + timedelta(seconds=float(rng.uniform(0.3, 2.5))), plate_read=plate,
                                 confidence=round(conf - 0.1, 3), lane=3 - lane, direction=compass(brg)))
    df = pd.DataFrame(rows)
    # camera CAM07 has a clock that runs ahead, drifting from 0 to about 6 minutes over the period
    m = df.camera_id == "CAM07"
    frac = (df.loc[m, "timestamp"] - pd.Timestamp(ANPR_START)) / (pd.Timestamp(ANPR_END) - pd.Timestamp(ANPR_START))
    df.loc[m, "timestamp"] = df.loc[m, "timestamp"] + pd.to_timedelta(frac * 6 * 60, unit="s")
    df["timestamp"] = pd.to_datetime(df.timestamp).dt.floor("s")
    return df.sort_values(["timestamp", "camera_id"]).reset_index(drop=True)


def _gps(rng, trips, w, s, tracked, rh_car, rentals):
    """Tracker pings: every ~30 s while driving, every ~15 min while parked, with jitter, gaps and battery."""
    devices = {s.lead_car: "GT-4471", s.trk_car: "GT-4472", rh_car: "GT-3305"}
    windows = dict(tracked)
    # tracker GT-3305 is moved from the night-shift worker's car to the van rented for the 7 May shipment
    van5 = s.rental_vans[SHIPMENT_DATES[4]]
    devices[van5] = "GT-3305"
    # placed on the van shortly after it was rented, taken off just before it went back
    r5 = next(r for r in rentals if r["plate"] == van5 and r["out"].date() <= SHIPMENT_DATES[4] <= r["returned"].date())
    windows[van5] = (r5["out"] + timedelta(minutes=25), r5["returned"] - timedelta(minutes=20))
    rows = []
    by_plate = {}
    for tr in trips:
        if tr["plate"] in windows:
            by_plate.setdefault(tr["plate"], []).append(tr)
    for plate, trs in by_plate.items():
        a, b = windows[plate]
        a_utc = local_to_utc(a if isinstance(a, datetime) else datetime.combine(a, time(10)))
        b_utc = local_to_utc(b if isinstance(b, datetime) else datetime.combine(b, time(10)))
        trs = sorted(trs, key=lambda t: t["start"])
        dev = devices[plate]
        battery = 100.0
        t = a_utc
        pos = trs[0]["points"][0][1:] if trs else (52.1, 3.3)
        dead_until = None

        def ping(ts, la, lo, spd):
            nonlocal battery, dead_until
            if dead_until and ts < dead_until:
                return
            if dead_until and ts >= dead_until:
                dead_until = None
                battery = 100.0
            if battery <= 0:
                dead_until = ts + timedelta(hours=float(rng.uniform(20, 40)))  # until someone swaps the battery
                return
            la, lo = jitter(rng, la, lo, 7 if spd > 2 else 12)
            if rng.random() < 0.004:   # a bad fix: reflections give a position kilometres away
                la += float(rng.choice([-1, 1]) * rng.uniform(0.015, 0.04))
                lo += float(rng.choice([-1, 1]) * rng.uniform(0.02, 0.06))
            rows.append(dict(device_id=dev, timestamp_utc=ts.replace(microsecond=0), lat=round(la, 6), lon=round(lo, 6),
                             speed_kmh=round(max(0.0, spd + rng.normal(0, 1.5)), 1), battery_pct=int(battery)))

        for tr in trs:
            if tr["end"] < a_utc or tr["start"] > b_utc:
                continue
            # parked until this trip starts
            while t < tr["start"] - timedelta(minutes=15):
                t += timedelta(minutes=float(rng.uniform(14, 16)))
                battery -= 0.07
                if ZONES["CENTRE"].contains(*pos) and rng.random() < 0.9:
                    continue  # underground car park, no fix
                ping(t, pos[0], pos[1], 0.0)
            t = tr["start"]
            pts = tr["points"]
            for (t0, la0, lo0), (t1, la1, lo1) in zip(pts[:-1], pts[1:]):
                seg = (t1 - t0).total_seconds()
                if seg <= 0:
                    continue
                km = float(haversine_km(la0, lo0, la1, lo1))
                spd = km / (seg / 3600) if seg else 0
                tt = t0
                while tt < t1:
                    if tt > b_utc or tt < a_utc:
                        tt += timedelta(seconds=30)
                        continue
                    f = (tt - t0).total_seconds() / seg
                    ping(tt, la0 + f * (la1 - la0), lo0 + f * (lo1 - lo0), spd)
                    battery -= 0.012
                    tt += timedelta(seconds=float(rng.uniform(25, 35)))
                    if rng.random() < 0.01:
                        rows.append(dict(rows[-1])) if rows else None  # duplicate message
            t = tr["end"]
            pos = tr["end_pt"]
        while t + timedelta(minutes=15) < b_utc:
            t += timedelta(minutes=15)
            battery -= 0.07
            ping(t, pos[0], pos[1], 0.0)
    df = pd.DataFrame(rows)
    return df.sort_values(["device_id", "timestamp_utc"]).reset_index(drop=True)
