"""The static world: places, people, companies, workers, phones, vehicles, accounts, cell sites.

Everything here is fixed for the whole simulation period. Activity (calls, trips, shifts,
transactions) is generated in the other modules from these tables. The storyline cast is
chosen here too, so that every module refers to the same people.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd

from .common import (
    BANK_CODES, COMPANY_TRADES, COMPANY_WORDS, FIRST_NAMES_F, FIRST_NAMES_M, HANDSET_MODELS,
    LAST_NAMES, LEGAL_FORMS, NODE_ZONE, STREET_PARTS_A, STREET_PARTS_B, WAREHOUSES, ZONES,
    bearing_deg, haversine_km, make_iban, make_imei, make_msisdn, make_plate, rng_for,
)

VEHICLE_MAKES = {
    "Vanta": ["Civo", "Arro", "Stella Estate"],
    "Kordo": ["K3", "K5", "Traveller"],
    "Breva": ["Mini", "Sport", "Familia"],
    "Moltz": ["Cargo", "Cargo L", "City Van"],
    "Saro": ["S1", "S4 Hybrid", "SUV 7"],
    "Tellan": ["Urban", "Touring"],
}
VAN_MODELS = [("Moltz", "Cargo"), ("Moltz", "Cargo L"), ("Moltz", "City Van"), ("Kordo", "Traveller")]
COLOURS = ["grey", "grey", "black", "black", "white", "white", "blue", "silver", "silver", "red", "green", "beige"]

POSTCODE_BASE = {"CENTRE": 9901, "NORTH": 9911, "SOUTH": 9921, "WEST": 9931, "OOSTMEER": 9951,
                 "KREEK": 9961, "SLIKKEN": 9941, "DISTRI": 9945, "VCT": 9946, "FRUIT": 9947, "HAVENHUIS": 9931}
TOWN = {"CENTRE": "Veldhaven", "NORTH": "Veldhaven", "SOUTH": "Veldhaven", "WEST": "Veldhaven",
        "OOSTMEER": "Oostmeer", "KREEK": "Kreek", "SLIKKEN": "Veldhaven", "DISTRI": "Veldhaven",
        "VCT": "Veldhaven", "FRUIT": "Veldhaven", "HAVENHUIS": "Veldhaven"}


@dataclass
class World:
    addresses: pd.DataFrame = None
    persons: pd.DataFrame = None
    companies: pd.DataFrame = None
    officers: pd.DataFrame = None
    workers: pd.DataFrame = None
    subscriptions: pd.DataFrame = None
    handsets: pd.DataFrame = None
    cells: pd.DataFrame = None
    sites: pd.DataFrame = None
    vehicles: pd.DataFrame = None
    accounts: pd.DataFrame = None
    cast: dict = field(default_factory=dict)      # role -> id(s)
    contacts: dict = field(default_factory=dict)  # person_id -> list of person_ids


# --------------------------------------------------------------------------- addresses
def build_addresses(rng) -> pd.DataFrame:
    plan = [("CENTRE", 230, "residential"), ("NORTH", 340, "residential"), ("SOUTH", 340, "residential"),
            ("WEST", 240, "residential"), ("OOSTMEER", 250, "residential"), ("KREEK", 250, "residential"),
            ("CENTRE", 120, "business"), ("SLIKKEN", 140, "business"), ("DISTRI", 20, "business"),
            ("VCT", 3, "business"), ("FRUIT", 2, "business")]
    rows = []
    used_streets = set()
    aid = 100001
    for zone, n, kind in plan:
        z = ZONES[zone]
        n_streets = max(1, n // 22)
        streets = []
        while len(streets) < n_streets:
            if zone in ("SLIKKEN", "DISTRI", "VCT", "FRUIT"):
                s = f"{rng.choice(STREET_PARTS_A)}{rng.choice(['weg', 'kade', 'straat'])}"
            else:
                s = f"{rng.choice(STREET_PARTS_A)}{rng.choice(STREET_PARTS_B)}"
            key = (TOWN[zone], s)
            if key not in used_streets:
                used_streets.add(key)
                # each street has its own small stretch inside the zone
                lat0, lon0 = z.sample(rng)
                streets.append((s, float(lat0[0]), float(lon0[0]), rng.uniform(0, np.pi)))
        counters = {s[0]: 0 for s in streets}
        for i in range(n):
            s, slat, slon, ang = streets[i % n_streets]
            counters[s] += 1
            num = counters[s] * (2 if kind == "residential" else 3) - (1 if rng.random() < 0.5 else 0)
            t = counters[s] * 0.00035
            lat = min(max(slat + t * np.sin(ang) + rng.normal(0, 0.0001), z.lat0), z.lat1)
            lon = min(max(slon + t * np.cos(ang) + rng.normal(0, 0.0001), z.lon0), z.lon1)
            addition = ""
            if kind == "residential" and rng.random() < 0.12:
                addition = str(rng.choice(["A", "B", "1", "2", "-3", "bis"]))
            if kind == "business" and rng.random() < 0.25:
                addition = f"unit {rng.integers(1, 12)}"
            pc_num = POSTCODE_BASE[zone] + (sum(map(ord, s)) % 5)
            pc = f"{pc_num} {chr(65 + rng.integers(0, 20))}{chr(65 + rng.integers(0, 20))}"
            rows.append(dict(address_id=aid, street=s, number=int(num), addition=addition, postcode=pc,
                             town=TOWN[zone], zone=zone, kind=kind, lat=round(lat, 6), lon=round(lon, 6),
                             node=NODE_ZONE[zone]))
            aid += 1
    # Havenhuis: one building that is the registered address of many companies
    hz = ZONES["HAVENHUIS"]
    rows.append(dict(address_id=aid, street="Kadeplein", number=1, addition="", postcode="9931 KP",
                     town="Veldhaven", zone="HAVENHUIS", kind="business", lat=round(hz.centre[0], 6),
                     lon=round(hz.centre[1], 6), node=NODE_ZONE["HAVENHUIS"]))
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- persons
def build_persons(rng, addresses: pd.DataFrame, n=2500) -> pd.DataFrame:
    res = addresses[addresses.kind == "residential"].address_id.to_numpy()
    rows = []
    pid = 1
    # households of 1-4 persons; family members often share a last name
    while pid <= n:
        addr = int(rng.choice(res))
        size = int(rng.choice([1, 1, 2, 2, 2, 3, 3, 4]))
        last = str(rng.choice(LAST_NAMES))
        for k in range(size):
            if pid > n:
                break
            sex = "M" if rng.random() < 0.52 else "F"
            first = str(rng.choice(FIRST_NAMES_M if sex == "M" else FIRST_NAMES_F))
            ln = last if (k < 2 or rng.random() < 0.8) else str(rng.choice(LAST_NAMES))
            if k >= 2:
                age = int(rng.integers(18, 26))
            else:
                age = int(rng.integers(21, 68))
            dob = date(2026 - age, 1, 1) + timedelta(days=int(rng.integers(0, 365)))
            rows.append(dict(person_id=f"P{pid:05d}", first_name=first, last_name=ln, sex=sex,
                             date_of_birth=dob, address_id=addr))
            pid += 1
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- companies
EMPLOYERS = {
    "VCT": ("Veldhaven Container Terminal B.V.", "5222", "VCT"),
    "FRUIT": ("Fruitkade Terminals B.V.", "5224", "FRUIT"),
    "W1": ("Westwal Warehousing B.V.", "5210", "DISTRI"),
    "W2": ("Noordkust Logistics B.V.", "5210", "DISTRI"),
    "W3": ("Delta Distributie B.V.", "5210", "DISTRI"),
}


def build_companies(rng, addresses: pd.DataFrame, persons: pd.DataFrame):
    biz = addresses[addresses.kind == "business"]
    havenhuis = int(addresses.loc[addresses.zone == "HAVENHUIS", "address_id"].iloc[0])
    rows = []
    names = set()
    reg = 70_000_001

    def new_reg():
        nonlocal reg
        reg += int(rng.integers(13, 9_000))
        return str(reg)

    # the big employers first
    for key, (name, code, zone) in EMPLOYERS.items():
        a = biz[biz.zone == zone].address_id
        rows.append(dict(register_number=new_reg(), name=name, legal_form="B.V.", former_name="",
                         founded=date(int(rng.integers(1985, 2012)), int(rng.integers(1, 13)), 1),
                         dissolved=None, activity_code=code, address_id=int(a.iloc[0]), key=key))
        names.add(name)
    # hauliers (needed for the gate data), rental firms
    special = [("Baken Transport", "4941", "TRANSPORT")] * 0
    while len(rows) < 600:
        word = str(rng.choice(COMPANY_WORDS))
        trade, code = COMPANY_TRADES[int(rng.integers(0, len(COMPANY_TRADES)))]
        form = str(rng.choice(LEGAL_FORMS))
        if trade == "Holding" and form == "Holding B.V.":
            form = "B.V."
        if form == "Eenmanszaak":
            name = f"{word} {trade}"
        else:
            name = f"{word} {trade} {form}"
        if name in names:
            continue
        names.add(name)
        founded = date(int(rng.integers(1990, 2026)), int(rng.integers(1, 13)), int(rng.integers(1, 28)))
        if founded > date(2025, 12, 31):
            founded = date(2025, int(rng.integers(1, 12)), int(rng.integers(1, 28)))
        dissolved = None
        if rng.random() < 0.06:
            dissolved = founded + timedelta(days=int(rng.integers(200, 3000)))
            if dissolved > date(2026, 6, 30):
                dissolved = None
        addr = int(rng.choice(biz.address_id)) if rng.random() > 0.065 else havenhuis
        rows.append(dict(register_number=new_reg(), name=name, legal_form=form, former_name="",
                         founded=founded, dissolved=dissolved, activity_code=code, address_id=addr, key=""))
    df = pd.DataFrame(rows)
    df["kind"] = np.where(df.activity_code.isin(["4941", "5229"]), "haulier", "other")
    return df


# --------------------------------------------------------------------------- workers
ROLES = {
    "VCT": [("straddle carrier driver", 90), ("crane operator", 30), ("planner", 15), ("lasher", 40),
            ("gate clerk", 15), ("shift leader", 10), ("technician", 20)],
    "FRUIT": [("reefer technician", 15), ("forklift driver", 25), ("checker", 15), ("shift leader", 5)],
    "W1": [("order picker", 30), ("reach truck operator", 15), ("team leader", 5)],
    "W2": [("order picker", 40), ("reach truck operator", 25), ("team leader", 5)],
    "W3": [("order picker", 30), ("reach truck operator", 15), ("team leader", 5)],
}
OFFICE_ROLES = {"planner", "team leader"}


def build_workers(rng, persons: pd.DataFrame, companies: pd.DataFrame):
    eligible = persons[(persons.date_of_birth > date(1960, 1, 1)) & (persons.date_of_birth < date(2006, 1, 1))]
    pool = list(rng.permutation(eligible.person_id.to_numpy()))
    rows = []
    pno = 4100
    badge = 710000
    for emp, roles in ROLES.items():
        reg = companies.loc[companies.key == emp, "register_number"].iloc[0]
        for role, n in roles:
            for _ in range(n):
                pid = pool.pop()
                pno += int(rng.integers(1, 7))
                badge += int(rng.integers(3, 40))
                if role in OFFICE_ROLES:
                    pattern = "office"
                elif role in ("gate clerk", "technician", "reefer technician"):
                    pattern = "two-shift"
                else:
                    pattern = "three-shift"
                rows.append(dict(person_id=pid, employer=emp, employer_register=reg, role=role,
                                 personnel_no=f"{emp}-{pno}", badge_id=f"B{badge}",
                                 shift_pattern=pattern, team=str(rng.choice(list("ABCDE"))),
                                 employed_since=date(int(rng.integers(2005, 2026)), int(rng.integers(1, 13)), 1)))
    df = pd.DataFrame(rows)
    df.loc[df.employed_since > date(2025, 12, 1), "employed_since"] = date(2025, 9, 1)
    return df


# --------------------------------------------------------------------------- cell sites
def build_cells(rng):
    plan = [("VCT", 9), ("FRUIT", 4), ("DISTRI", 5), ("SLIKKEN", 6), ("CENTRE", 14), ("NORTH", 16),
            ("SOUTH", 16), ("WEST", 12), ("OOSTMEER", 10), ("KREEK", 10), ("HAVENHUIS", 1)]
    sites = []
    sid = 1
    for zone, n in plan:
        z = ZONES[zone]
        lat, lon = z.sample(rng, n)
        for la, lo in zip(lat, lon):
            sites.append(dict(site_id=f"VH{sid:04d}", lat=round(float(la), 5), lon=round(float(lo), 5), zone=zone))
            sid += 1
    # rural sites along the roads and coast
    while len(sites) < 140:
        la = rng.uniform(52.03, 52.27)
        lo = rng.uniform(3.10, 3.55)
        sites.append(dict(site_id=f"VH{sid:04d}", lat=round(float(la), 5), lon=round(float(lo), 5), zone="RURAL"))
        sid += 1
    sites = pd.DataFrame(sites)

    rows = []
    cid = 31000
    lac_of_zone = {"VCT": 4101, "FRUIT": 4101, "DISTRI": 4101, "SLIKKEN": 4102, "HAVENHUIS": 4103,
                   "CENTRE": 4103, "NORTH": 4104, "SOUTH": 4105, "WEST": 4103, "OOSTMEER": 4106,
                   "KREEK": 4107, "RURAL": 4108}
    renumbered = set(rng.choice(sites.site_id, 18, replace=False))
    for s in sites.itertuples():
        rot = float(rng.uniform(0, 120))
        techs = ["LTE"] + (["GSM"] if rng.random() < 0.45 else []) + (["NR"] if s.zone in ("CENTRE", "VCT") and rng.random() < 0.5 else [])
        for t in techs:
            for k in range(3):
                cid += int(rng.integers(1, 4))
                base = dict(site_id=s.site_id, lac=lac_of_zone[s.zone], technology=t,
                            azimuth=int(round((rot + 120 * k) % 360)),
                            beam_width=65 if t != "GSM" else 120, lat=s.lat, lon=s.lon)
                if s.site_id in renumbered:
                    rows.append(dict(cell_id=cid, valid_from=date(2026, 1, 1), valid_to=date(2026, 4, 14), **base))
                    rows.append(dict(cell_id=cid + 50_000, valid_from=date(2026, 4, 15), valid_to=None, **base))
                else:
                    rows.append(dict(cell_id=cid, valid_from=date(2026, 1, 1), valid_to=None, **base))
    return sites, pd.DataFrame(rows)


class CellModel:
    """Chooses which cell serves a phone at a location and moment."""

    def __init__(self, sites: pd.DataFrame, cells: pd.DataFrame, rng):
        self.sites = sites.reset_index(drop=True)
        self.rng = rng
        self.slat = self.sites.lat.to_numpy()
        self.slon = self.sites.lon.to_numpy()
        self.by_site = {}
        for c in cells.itertuples():
            vt = c.valid_to if isinstance(c.valid_to, date) else None
            self.by_site.setdefault(c.site_id, []).append((c.cell_id, c.technology, c.azimuth, c.valid_from, vt))

    def serve(self, lat, lon, when: datetime, tech_pref=None):
        d = haversine_km(lat, lon, self.slat, self.slon)
        order = np.argsort(d)[:3]
        r = self.rng.random()
        pick = order[0] if r < 0.72 else (order[1] if r < 0.93 else order[2])
        site = self.sites.site_id.iat[pick]
        day = when.date()
        cand = [c for c in self.by_site[site] if c[3] <= day and (c[4] is None or c[4] >= day)]
        techs = sorted({c[1] for c in cand})
        if tech_pref and tech_pref in techs:
            t = tech_pref
        else:
            t = "LTE" if "LTE" in techs and self.rng.random() < 0.8 else techs[int(self.rng.integers(0, len(techs)))]
        cand = [c for c in cand if c[1] == t]
        b = float(bearing_deg(self.slat[pick], self.slon[pick], lat, lon))
        best = min(cand, key=lambda c: abs(((c[2] - b) + 180) % 360 - 180))
        return int(best[0])


# --------------------------------------------------------------------------- phones
def build_phones(rng, persons: pd.DataFrame):
    providers = np.array(["A", "B", "C"])
    mnc = {"A": "20490", "B": "20491", "C": "20492"}
    subs, hands = [], []
    used = set()

    def number():
        while True:
            n = make_msisdn(rng)
            if n not in used:
                used.add(n)
                return n

    tacs = list(HANDSET_MODELS)
    smart = [t for t in tacs if not t.startswith("99033")]
    imsi_counter = {"A": 1_000_000_000, "B": 2_000_000_000, "C": 3_000_000_000}

    def add_sub(owner, provider, start, end, kind, handset_tac=None):
        imsi_counter[provider] += int(rng.integers(1, 99_999))
        imsi = mnc[provider] + f"{imsi_counter[provider]:010d}"
        msisdn = number()
        subs.append(dict(msisdn=msisdn, imsi=imsi, provider=provider, start=start, end=end,
                         owner_person_id=owner, contract=kind))
        tac = handset_tac or str(rng.choice(smart))
        imei = make_imei(rng, tac)
        hands.append(dict(imsi=imsi, imei=imei, first_seen=start, last_seen=end))
        return msisdn, imsi, imei

    for p in persons.itertuples():
        if rng.random() < 0.93:
            prov = str(rng.choice(providers, p=[0.45, 0.35, 0.20]))
            start = date(int(rng.integers(2012, 2026)), int(rng.integers(1, 13)), int(rng.integers(1, 28)))
            add_sub(p.person_id, prov, start, None, "postpaid")
        if rng.random() < 0.10:
            prov = str(rng.choice(providers, p=[0.5, 0.3, 0.2]))
            add_sub(p.person_id, prov, date(int(rng.integers(2018, 2026)), 3, 1), None, "business")
    # unregistered prepaid cards
    for _ in range(390):
        prov = str(rng.choice(providers, p=[0.3, 0.45, 0.25]))
        start = date(2026, 1, 1) + timedelta(days=int(rng.integers(-400, 150)))
        end = None if rng.random() < 0.7 else start + timedelta(days=int(rng.integers(20, 200)))
        add_sub(None, prov, start, end, "prepaid", handset_tac=str(rng.choice(tacs)))
    subs = pd.DataFrame(subs)
    hands = pd.DataFrame(hands)
    # some people replace their phone during the period
    swap_idx = rng.choice(len(hands), 260, replace=False)
    extra = []
    for i in swap_idx:
        h = hands.iloc[i]
        when = date(2026, 1, 15) + timedelta(days=int(rng.integers(0, 150)))
        hands.at[i, "last_seen"] = when
        extra.append(dict(imsi=h.imsi, imei=make_imei(rng, str(rng.choice(smart))), first_seen=when, last_seen=None))
    hands = pd.concat([hands, pd.DataFrame(extra)], ignore_index=True)
    # number porting: a few subscriptions move provider (same number, new IMSI)
    port_rows = []
    for i in rng.choice(np.where(subs.contract == "postpaid")[0], 60, replace=False):
        s = subs.iloc[i]
        when = date(2026, 2, 1) + timedelta(days=int(rng.integers(0, 120)))
        newprov = str(rng.choice([p for p in "ABC" if p != s.provider]))
        imsi_counter[newprov] += int(rng.integers(1, 99_999))
        new_imsi = mnc[newprov] + f"{imsi_counter[newprov]:010d}"
        subs.at[i, "end"] = when - timedelta(days=1)
        port_rows.append(dict(msisdn=s.msisdn, imsi=new_imsi, provider=newprov, start=when, end=None,
                              owner_person_id=s.owner_person_id, contract=s.contract))
        imei = hands.loc[hands.imsi == s.imsi, "imei"].iloc[-1]
        hands = pd.concat([hands, pd.DataFrame([dict(imsi=new_imsi, imei=imei, first_seen=when, last_seen=None)])],
                          ignore_index=True)
    subs = pd.concat([subs, pd.DataFrame(port_rows)], ignore_index=True)
    return subs, hands, number, imsi_counter, mnc


# --------------------------------------------------------------------------- vehicles
def build_vehicles(rng, persons, companies, workers):
    rows = []
    used = set()

    def plate():
        while True:
            p = make_plate(rng)
            if p not in used:
                used.add(p)
                return p

    drivers = persons[persons.date_of_birth < date(2008, 1, 1)]
    owner_ids = rng.choice(drivers.person_id, 1380, replace=False)
    # most workers drive to work
    worker_set = set(workers.person_id)
    owner_ids = list(dict.fromkeys(list(workers.person_id[rng.random(len(workers)) < 0.8]) + list(owner_ids)))[:1400]
    for pid in owner_ids:
        make = str(rng.choice(list(VEHICLE_MAKES)))
        if make == "Moltz":
            make = "Vanta"
        rows.append(dict(plate=plate(), make=make, model=str(rng.choice(VEHICLE_MAKES[make])),
                         colour=str(rng.choice(COLOURS)), vehicle_type="passenger car", keeper_type="person",
                         keeper_id=pid, keeper_since=date(int(rng.integers(2014, 2026)), int(rng.integers(1, 13)), 1),
                         first_registration=date(int(rng.integers(2008, 2026)), int(rng.integers(1, 13)), 1)))
    hauliers = companies[companies.kind == "haulier"].register_number.to_numpy()
    others = companies[(companies.kind == "other") & (companies.key == "")].register_number.to_numpy()
    for _ in range(290):
        owner = str(rng.choice(hauliers if rng.random() < 0.6 else others))
        mk, md = VAN_MODELS[int(rng.integers(0, len(VAN_MODELS)))]
        rows.append(dict(plate=plate(), make=mk, model=md, colour=str(rng.choice(["white", "white", "grey", "blue"])),
                         vehicle_type="van" if rng.random() < 0.7 else "truck", keeper_type="company", keeper_id=owner,
                         keeper_since=date(int(rng.integers(2016, 2026)), int(rng.integers(1, 13)), 1),
                         first_registration=date(int(rng.integers(2012, 2026)), int(rng.integers(1, 13)), 1)))
    df = pd.DataFrame(rows)
    df.loc[df.keeper_since < df.first_registration, "keeper_since"] = df.first_registration
    return df, plate


# --------------------------------------------------------------------------- accounts
def build_accounts(rng, persons, companies):
    rows = []
    used = set()

    def iban(bank):
        while True:
            x = make_iban(rng, BANK_CODES[bank])
            if x not in used:
                used.add(x)
                return x

    adults = persons[persons.date_of_birth < date(2008, 6, 1)]
    for pid in rng.choice(adults.person_id, 1450, replace=False):
        bank = "A" if rng.random() < 0.6 else "B"
        rows.append(dict(iban=iban(bank), bank=bank, holder_type="person", holder_id=pid,
                         opened=date(int(rng.integers(2000, 2026)), int(rng.integers(1, 13)), 1), closed=None))
    for c in companies.itertuples():
        if rng.random() < 0.92 or c.key:
            bank = "A" if rng.random() < 0.5 else "B"
            opened = max(c.founded, date(2000, 1, 1)) + timedelta(days=int(rng.integers(0, 60)))
            rows.append(dict(iban=iban(bank), bank=bank, holder_type="company", holder_id=c.register_number,
                             opened=opened, closed=c.dissolved))
    return pd.DataFrame(rows), iban


# --------------------------------------------------------------------------- social contacts
def build_contacts(rng, persons, workers):
    """Each person gets a list of people they talk to: household, colleagues, friends."""
    contacts = {pid: set() for pid in persons.person_id}
    for _, g in persons.groupby("address_id"):
        ids = list(g.person_id)
        for a in ids:
            contacts[a].update(x for x in ids if x != a)
    for _, g in workers.groupby(["employer", "team"]):
        ids = list(g.person_id)
        for a in ids:
            contacts[a].update(rng.choice(ids, min(len(ids), 4), replace=False))
    allp = persons.person_id.to_numpy()
    for a in allp:
        contacts[a].update(rng.choice(allp, int(rng.integers(3, 12)), replace=False))
    for a in allp:
        contacts[a].discard(a)
        for b in list(contacts[a]):
            contacts[b].add(a)
    return {k: sorted(v) for k, v in contacts.items()}


def build_world() -> World:
    rng = rng_for("world")
    w = World()
    w.addresses = build_addresses(rng)
    w.persons = build_persons(rng, w.addresses)
    w.companies = build_companies(rng, w.addresses, w.persons)
    w.workers = build_workers(rng, w.persons, w.companies)
    w.sites, w.cells = build_cells(rng)
    w.subscriptions, w.handsets, w._new_number, w._imsi_counter, w._mnc = build_phones(rng, w.persons)
    w.vehicles, w._new_plate = build_vehicles(rng, w.persons, w.companies, w.workers)
    w.accounts, w._new_iban = build_accounts(rng, w.persons, w.companies)
    w.contacts = build_contacts(rng, w.persons, w.workers)
    w.cellmodel = CellModel(w.sites, w.cells, rng_for("cells"))
    return w
