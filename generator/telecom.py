"""Telecom: call detail records for requested numbers (three providers, three formats), cell dumps,
subscriptions and handset history."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta

import numpy as np
import pandas as pd

from .common import ZONES, daterange, haversine_km, jitter, local_to_utc, rng_for, utc_to_local
from .story import ARREST_DATE, PREPAID_PERIODS, SHIPMENT_DATES, Story
from .world import World

WORK_PT = {"VCT": (52.168, 3.080), "W1": (52.106, 3.118), "W2": (52.110, 3.135), "W3": (52.114, 3.150), "FRUIT": (52.134, 3.072)}
FENCE = (52.1626, 3.1134)
SHIFT = {"V": (6, 14), "L": (14, 22), "N": (22, 6), "K": (8, 17)}
CDR_START, CDR_END = datetime(2026, 1, 1), datetime.combine(ARREST_DATE, time(6))


class Whereabouts:
    """Where is a person at a given local time? Home, work, or somewhere in town."""

    def __init__(self, w: World, s: Story, actual: pd.DataFrame, rng):
        self.rng = rng
        addr = w.addresses.set_index("address_id")
        self.home = {p.person_id: (addr.at[p.address_id, "lat"], addr.at[p.address_id, "lon"]) for p in w.persons.itertuples()}
        self.emp = dict(zip(w.workers.person_id, w.workers.employer))
        self.shift = actual.set_index(["person_id", "date"]).actual.to_dict()
        self.day_spot = {}
        self.zones = [ZONES[z] for z in ("CENTRE", "CENTRE", "NORTH", "SOUTH", "WEST", "OOSTMEER", "KREEK", "SLIKKEN", "HAVENHUIS")]
        self.overrides = []  # (person_or_number, start_local, end_local, lat, lon)

    def at_work(self, pid, t):
        if pid not in self.emp:
            return False
        for d in (t.date(), t.date() - timedelta(days=1)):
            code = self.shift.get((pid, d))
            if code in SHIFT:
                a, b = SHIFT[code]
                st = datetime.combine(d, time(a))
                en = datetime.combine(d + timedelta(days=1 if b < a else 0), time(b))
                if st <= t < en:
                    return True
        return False

    def where(self, pid, t, number=None):
        for key, a, b, la, lo in self.overrides:
            if (key == pid or key == number) and a <= t < b:
                return jitter(self.rng, la, lo, 30)
        if pid is None:
            return None
        if self.at_work(pid, t):
            return jitter(self.rng, *WORK_PT[self.emp[pid]], 250)
        h = t.hour
        if h >= 23 or h < 7:
            return self.home[pid]
        key = (pid, t.date())
        if key not in self.day_spot:
            if self.rng.random() < 0.45:
                self.day_spot[key] = None
            else:
                z = self.zones[int(self.rng.integers(0, len(self.zones)))]
                la, lo = z.sample(self.rng)
                self.day_spot[key] = (float(la[0]), float(lo[0]), int(self.rng.integers(9, 17)), int(self.rng.integers(2, 6)))
        spot = self.day_spot[key]
        if spot and spot[2] <= h < spot[2] + spot[3]:
            return spot[0], spot[1]
        return self.home[pid]


def build_telecom(w: World, s: Story, actual: pd.DataFrame, vehicles: dict):
    rng = rng_for("telecom")
    wb = Whereabouts(w, s, actual, rng)
    subs = w.subscriptions.copy()
    hands = w.handsets.copy()
    cm = w.cellmodel

    main_number = {}
    for r in subs[subs.contract == "postpaid"].sort_values("start").itertuples():
        main_number.setdefault(r.owner_person_id, r.msisdn)
    owner_of = {r.msisdn: r.owner_person_id for r in subs.itertuples() if isinstance(r.owner_person_id, str)}
    provider_of = {}
    for r in subs.sort_values("start").itertuples():
        provider_of.setdefault(r.msisdn, []).append((r.start, r.end, r.provider, r.imsi))

    def prov_imsi(num, d):
        for a, b, p, imsi in provider_of.get(num, []):
            if a <= d and (b is None or (isinstance(b, date) and b >= d) or (not isinstance(b, date))):
                return p, imsi
        return provider_of[num][-1][2], provider_of[num][-1][3]

    imei_hist = {}
    for r in hands.itertuples():
        imei_hist.setdefault(r.imsi, []).append((r.first_seen, r.last_seen if isinstance(r.last_seen, date) else None, r.imei))

    def imei_of(imsi, d):
        best = None
        for a, b, imei in imei_hist.get(imsi, []):
            if a <= d and (b is None or b >= d):
                best = imei
        return best or (imei_hist.get(imsi) or [(None, None, "")])[-1][2]

    # the person behind each prepaid number of the organiser
    org = s.cast["ORG"]
    prepaid_user = {num: org for num, *_ in s.prepaid}
    user_of = dict(owner_of)
    user_of.update(prepaid_user)

    def num_of(role):
        return main_number[s.cast[role]]

    def active_prepaid(t):
        for num, imsi, a, b in s.prepaid:
            if a <= t.date() < b:
                return num
        return None

    # ---------------------------------------------------------------- storyline whereabouts
    for o in s.ops:
        a = o["start"] - timedelta(minutes=10)
        b = o["end"] + timedelta(minutes=10)
        for num, *_ in s.prepaid:
            wb.overrides.append((num, a, b, *FENCE))
        # the organiser left his own phone at home: his registered number stays in Kreek
        wb.overrides.append((main_number[org], a - timedelta(minutes=50), b + timedelta(minutes=50), *wb.home[org]))

    # ---------------------------------------------------------------- targets
    core_roles = ["ORG", "TRK", "DRV", "PLN", "WHS"]
    targets = {num_of(r): (CDR_START, CDR_END) for r in core_roles}
    for num, imsi, a, b in s.prepaid:
        targets[num] = (max(CDR_START, datetime.combine(a, time(0))), datetime.combine(b, time(0)) if b < ARREST_DATE else CDR_END)
    targets[s.unknown_prepaid] = (CDR_START, CDR_END)
    targets[num_of("RH_NIGHT")] = (datetime(2026, 3, 1), datetime(2026, 5, 1))
    targets[num_of("RH_SWAP")] = (datetime(2026, 2, 1), datetime(2026, 4, 1))
    # first-ring contacts: numbers that came up in an early analysis and were requested for a while
    ring = []
    for r in ("TRK", "DRV", "WHS"):
        for c in w.contacts[s.cast[r]][:3]:
            if c in main_number and main_number[c] not in targets:
                ring.append(main_number[c])
    for n in ring[:8]:
        st = datetime(2026, int(rng.integers(2, 5)), 1)
        targets[n] = (st, st + timedelta(days=int(rng.integers(30, 70))))
    s.truth["cdr_targets"] = sorted(targets)

    # ---------------------------------------------------------------- communication events
    events = []

    def comm(a_num, b_num, t, kind, dur):
        events.append((a_num, b_num, t, kind, dur))

    core_nums = {r: num_of(r) for r in core_roles}
    contact_numbers = {}
    for n in targets:
        pid = user_of.get(n)
        cs = [main_number[c] for c in w.contacts.get(pid, []) if c in main_number] if pid else []
        contact_numbers[n] = cs or list(rng.choice(list(main_number.values()), 8))

    def ordinary_day(n, d, lam):
        k = int(rng.poisson(lam))
        cs = contact_numbers[n]
        weights = 1 / np.arange(1, len(cs) + 1) ** 0.8
        weights /= weights.sum()
        for _ in range(k):
            hr = float(rng.choice(np.arange(24), p=_HOUR_P))
            t = datetime.combine(d, time(0)) + timedelta(hours=hr + float(rng.random()))
            kind = str(rng.choice(["voice", "sms", "data"], p=[0.30, 0.30, 0.40]))
            if kind == "data":
                comm(n, None, t, kind, int(rng.integers(30, 1800)))
                continue
            other = cs[int(rng.choice(len(cs), p=weights))]
            dur = int(rng.lognormal(4.2, 1.0)) if kind == "voice" else 0
            if rng.random() < 0.5:
                comm(n, other, t, kind, dur)
            else:
                comm(other, n, t, kind, dur)

    for n, (a, b) in targets.items():
        if n in prepaid_user or n == s.unknown_prepaid:
            continue
        lam = 22 if n in core_nums.values() else 14
        for d in daterange(a.date(), b.date()):
            ordinary_day(n, d, lam)

    # prepaid traffic: few contacts, bursts around shipments, quiet otherwise
    def prepaid_contacts(t):
        return [core_nums["TRK"], core_nums["DRV"], core_nums["PLN"], core_nums["WHS"], s.unknown_prepaid]

    for d in daterange(date(2026, 1, 1), ARREST_DATE):
        t0 = datetime.combine(d, time(0))
        num = active_prepaid(t0 + timedelta(hours=12))
        if not num:
            continue
        near = min(abs((d - sd).days) if d <= sd else 99 for sd in SHIPMENT_DATES + [date(2026, 3, 28)])
        after = min(((d - sd).days if d >= sd else 99) for sd in SHIPMENT_DATES)
        lam = 2.0 + (9 if near <= 3 else 0) + (5 if after <= 2 else 0)
        for _ in range(int(rng.poisson(lam))):
            t = t0 + timedelta(hours=float(rng.uniform(8, 23.9)))
            other = str(rng.choice(prepaid_contacts(t), p=[0.32, 0.22, 0.12, 0.10, 0.24]))
            kind = str(rng.choice(["voice", "sms"], p=[0.55, 0.45]))
            dur = int(rng.lognormal(3.6, 0.7)) if kind == "voice" else 0
            if rng.random() < 0.55:
                comm(num, other, t, kind, dur)
            else:
                comm(other, num, t, kind, dur)
        # the organiser's own phone and the prepaid are always together in daytime: a couple of data sessions
        for _ in range(int(rng.poisson(1.5))):
            comm(num, None, t0 + timedelta(hours=float(rng.uniform(9, 22))), "data", int(rng.integers(20, 300)))
        # the unknown prepaid also has its own life with numbers we never see again
        for _ in range(int(rng.poisson(1.2))):
            other = str(rng.choice(_STRANGERS))
            comm(s.unknown_prepaid, other, t0 + timedelta(hours=float(rng.uniform(0, 23.9))), "voice", int(rng.lognormal(4, 0.8)))

    # the operation nights: short calls between the fence and the driver, and to the trucker
    for o in s.ops:
        num = active_prepaid(o["start"])
        st = o["start"]
        if o["kind"] == "rip":
            comm(num, core_nums["DRV"], st - timedelta(minutes=float(rng.uniform(4, 9))), "voice", int(rng.integers(15, 40)))
            comm(core_nums["DRV"], num, st + timedelta(minutes=float(rng.uniform(25, 40))), "sms", 0)
            comm(num, core_nums["DRV"], o["end"] - timedelta(minutes=float(rng.uniform(3, 8))), "voice", int(rng.integers(10, 30)))
            comm(num, s.unknown_prepaid, o["end"] + timedelta(minutes=float(rng.uniform(30, 90))), "sms", 0)
            comm(num, core_nums["WHS"], o["end"] + timedelta(hours=float(rng.uniform(12, 16))), "voice", int(rng.integers(30, 90)))
        comm(num, core_nums["TRK"], st - timedelta(minutes=float(rng.uniform(55, 70))), "voice", int(rng.integers(20, 60)))
    # the phone swap: in the first days of each new prepaid, the organiser texts the core group the new number
    for num, imsi, a, b in s.prepaid[1:]:
        t = datetime.combine(a, time(10)) + timedelta(minutes=float(rng.uniform(0, 300)))
        for r in ("TRK", "DRV", "PLN", "WHS"):
            t += timedelta(minutes=float(rng.uniform(1, 20)))
            comm(num, core_nums[r], t, "sms", 0)

    ev = pd.DataFrame(events, columns=["a", "b", "start_local", "kind", "dur"]).sort_values("start_local").reset_index(drop=True)
    ev = ev[(ev.start_local >= CDR_START) & (ev.start_local < CDR_END)]

    # ---------------------------------------------------------------- per-target CDR rows
    rows = []
    for e in ev.itertuples(index=False):
        for party, other, direction in ((e.a, e.b, "out"), (e.b, e.a, "in")):
            if party is None or party not in targets:
                continue
            a, b = targets[party]
            if not (a <= e.start_local < b):
                continue
            pid = user_of.get(party)
            loc = wb.where(pid, e.start_local, number=party)
            if loc is None:
                loc = jitter(rng, 52.14, 3.30, 3000)
            cell = cm.serve(loc[0], loc[1], e.start_local)
            prov, imsi = prov_imsi(party, e.start_local.date())
            rows.append(dict(target=party, provider=prov, direction=direction,
                             a_number=e.a, b_number=e.b if e.b is not None else "", start_local=e.start_local.replace(microsecond=0),
                             duration_s=int(e.dur), event_type=e.kind, cell_id=cell, imsi=imsi,
                             imei=imei_of(imsi, e.start_local.date())))
    cdr = pd.DataFrame(rows)
    dump = _cell_dumps(w, s, wb, rng, main_number, user_of)
    return dict(cdr=cdr, dump=dump, subscriptions=subs, handsets=hands, comm=ev)


_HOUR_P = np.array([0.2, 0.1, 0.05, 0.05, 0.05, 0.1, 0.5, 1.5, 3, 4, 4.5, 5, 5.5, 5, 4.5, 4.5, 5, 5.5, 6, 6, 5.5, 4, 2.5, 1])
_HOUR_P = _HOUR_P / _HOUR_P.sum()
_STRANGERS = ["+3160" + f"{x:07d}" for x in (8100231, 8100877, 9944120, 7130052, 6602318)]


def _cell_dumps(w, s, wb, rng, main_number, user_of):
    """All phones seen on the cells around the terminal fence on two nights."""
    cm = w.cellmodel
    sites = w.sites
    d = haversine_km(FENCE[0], FENCE[1], sites.lat.to_numpy(), sites.lon.to_numpy())
    near_sites = set(sites.site_id[d < 3.0])
    cells = w.cells[w.cells.site_id.isin(near_sites)].cell_id.tolist()
    vct_staff = w.workers[w.workers.employer.isin(["VCT", "FRUIT"])].person_id.tolist()
    nights = [o for o in s.ops if o["kind"] == "rip" and o["date"] in (SHIPMENT_DATES[2], SHIPMENT_DATES[3])]
    rows = []
    subs = w.subscriptions
    for o in nights:
        a = datetime.combine(o["date"] + timedelta(days=1), time(0, 30))
        b = datetime.combine(o["date"] + timedelta(days=1), time(4, 30))
        present = []
        for pid in vct_staff:
            if wb.at_work(pid, a + timedelta(hours=1)) and pid in main_number:
                present.append((main_number[pid], pid))
        org_num = next(n for n, i, x, y in s.prepaid if x <= o["date"] < y)
        present.append((org_num, s.cast["ORG"]))
        # passers-by on the Havenweg and night traffic
        others = rng.choice(list(main_number.items()), 25, replace=False)
        present += [(n, p) for p, n in others]
        for num, pid in present:
            n_ev = int(rng.poisson(5 if num != org_num else 9))
            for _ in range(n_ev):
                t = a + (b - a) * float(rng.random())
                if num == org_num and not (o["start"] - timedelta(minutes=10) <= t < o["end"] + timedelta(minutes=10)):
                    t = o["start"] + (o["end"] - o["start"]) * float(rng.random())
                loc = wb.where(pid, t, number=num)
                if num not in (org_num,) and pid not in vct_staff:
                    loc = jitter(rng, 52.148, 3.16, 1500)  # driving past
                cell = cm.serve(loc[0], loc[1], t)
                if cell not in cells:
                    continue
                sub = subs[subs.msisdn == num].iloc[-1]
                hs = w.handsets[w.handsets.imsi == sub.imsi]
                rows.append(dict(msisdn=num, imsi=sub.imsi, imei=hs.imei.iloc[-1], provider=sub.provider,
                                 timestamp=t.replace(microsecond=0), cell_id=cell,
                                 event_type=str(rng.choice(["data", "voice", "sms", "location update"], p=[0.5, 0.15, 0.15, 0.2])),
                                 dump_request=f"VD-{o['date']:%m%d}"))
    return pd.DataFrame(rows).sort_values(["timestamp"]).reset_index(drop=True)
