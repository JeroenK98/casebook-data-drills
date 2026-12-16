"""The storylines: who is involved, which objects they use, and when things happen.

The cast is drawn from the world so that storyline people also have ordinary lives in the
data (family, colleagues, commutes). Red herrings are chosen here as well.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

import numpy as np
import pandas as pd

from .common import HANDSET_MODELS, ZONES, make_imei, rng_for
from .world import World

# Thursdays on which the weekly west-coast South America service brings a contaminated reefer
SHIPMENT_DATES = [date(2026, 2, 12), date(2026, 3, 5), date(2026, 3, 26),
                  date(2026, 4, 16), date(2026, 5, 7), date(2026, 5, 28)]
# The night of the clock change (Sat 28 -> Sun 29 March): a reconnaissance drive by the convoy
RECON_NIGHT = date(2026, 3, 28)
ARREST_DATE = date(2026, 6, 2)

# The organiser's prepaid numbers, each used for a period (start inclusive, end exclusive)
PREPAID_PERIODS = [(date(2025, 12, 1), date(2026, 2, 18)), (date(2026, 2, 18), date(2026, 3, 31)),
                   (date(2026, 3, 31), date(2026, 5, 12)), (date(2026, 5, 12), ARREST_DATE)]


@dataclass
class Story:
    cast: dict = field(default_factory=dict)
    prepaid: list = field(default_factory=list)        # [(msisdn, imsi, start, end)]
    prepaid_handsets: list = field(default_factory=list)
    unknown_prepaid: str = ""                          # unidentified number in the network
    front_company: str = ""
    front_iban: str = ""
    stash_address: int = 0
    lead_car: str = ""
    trk_car: str = ""
    rental_vans: dict = field(default_factory=dict)    # shipment date -> plate
    rental_company: str = ""
    shipments: list = field(default_factory=list)      # filled by port module
    ops: list = field(default_factory=list)            # night operations
    truth: dict = field(default_factory=dict)


def _pick(rng, df, **filters):
    d = df
    for k, v in filters.items():
        d = d[d[k] == v]
    return str(d.person_id.iloc[int(rng.integers(0, len(d)))])


def build_story(w: World) -> Story:
    rng = rng_for("story")
    s = Story()
    used = set()

    def worker(emp, role):
        cand = w.workers[(w.workers.employer == emp) & (w.workers.role == role) & (~w.workers.person_id.isin(used))]
        cand = cand[cand.shift_pattern != "office"] if role not in ("planner",) else cand
        pid = str(cand.person_id.iloc[int(rng.integers(0, len(cand)))])
        used.add(pid)
        return pid

    s.cast["DRV"] = worker("VCT", "straddle carrier driver")
    s.cast["PLN"] = worker("VCT", "planner")
    s.cast["WHS"] = worker("W2", "reach truck operator")
    s.cast["RH_SWAP"] = worker("VCT", "straddle carrier driver")
    s.cast["RH_NIGHT"] = worker("VCT", "crane operator")
    s.cast["SHIFTLEAD"] = worker("VCT", "shift leader")
    non_workers = w.persons[~w.persons.person_id.isin(w.workers.person_id)]
    men = non_workers[(non_workers.sex == "M") & (non_workers.date_of_birth > date(1975, 1, 1)) &
                      (non_workers.date_of_birth < date(1998, 1, 1))]
    for role in ("ORG", "TRK", "NOM", "RH_SNACK"):
        cand = men[~men.person_id.isin(used)]
        pid = str(cand.person_id.iloc[int(rng.integers(0, len(cand)))])
        used.add(pid)
        s.cast[role] = pid

    # move the organiser to Kreek and the trucker to Veldhaven Zuid
    kreek = w.addresses[(w.addresses.zone == "KREEK") & (w.addresses.kind == "residential")]
    zuid = w.addresses[(w.addresses.zone == "SOUTH") & (w.addresses.kind == "residential")]
    w.persons.loc[w.persons.person_id == s.cast["ORG"], "address_id"] = int(kreek.address_id.iloc[17])
    w.persons.loc[w.persons.person_id == s.cast["TRK"], "address_id"] = int(zuid.address_id.iloc[40])
    # make sure the main cast have postpaid phones, cars and accounts
    _ensure_personal_assets(w, s, rng)

    # ----- the organiser's network: tighten contacts
    core = [s.cast[k] for k in ("ORG", "TRK", "DRV", "PLN", "WHS")]
    for a in core:
        for b in core:
            if a != b and b not in w.contacts[a]:
                w.contacts[a].append(b)

    # ----- prepaid phones of the organiser
    tacs = [t for t in HANDSET_MODELS if t.startswith("99033")]
    h = [make_imei(rng, tacs[0]), make_imei(rng, tacs[1]), make_imei(rng, tacs[0])]
    s.prepaid_handsets = h
    subs, hands = [], []
    for i, (start, end) in enumerate(PREPAID_PERIODS):
        num = w._new_number()
        w._imsi_counter["B"] += int(rng.integers(1, 99_999))
        imsi = w._mnc["B"] + f"{w._imsi_counter['B']:010d}"
        s.prepaid.append((num, imsi, start, end))
        subs.append(dict(msisdn=num, imsi=imsi, provider="B", start=start, end=end - timedelta(days=1) if i < 3 else None,
                         owner_person_id=None, contract="prepaid"))
    # handset links: P1 in H0; P2 first two days in H0, then H1; P3 in H2; P4 first day in H2 then H1
    (n1, i1, a1, b1), (n2, i2, a2, b2), (n3, i3, a3, b3), (n4, i4, a4, b4) = s.prepaid
    hands += [dict(imsi=i1, imei=h[0], first_seen=a1, last_seen=b1 - timedelta(days=1)),
              dict(imsi=i2, imei=h[0], first_seen=a2, last_seen=a2 + timedelta(days=1)),
              dict(imsi=i2, imei=h[1], first_seen=a2 + timedelta(days=2), last_seen=b2 - timedelta(days=1)),
              dict(imsi=i3, imei=h[2], first_seen=a3, last_seen=b3 - timedelta(days=1)),
              dict(imsi=i4, imei=h[2], first_seen=a4, last_seen=a4),
              dict(imsi=i4, imei=h[1], first_seen=a4 + timedelta(days=1), last_seen=b4 - timedelta(days=1))]
    # an unidentified prepaid that talks to the organiser around each shipment (the supplier side)
    unk = w._new_number()
    w._imsi_counter["C"] += 77
    unk_imsi = w._mnc["C"] + f"{w._imsi_counter['C']:010d}"
    s.unknown_prepaid = unk
    subs.append(dict(msisdn=unk, imsi=unk_imsi, provider="C", start=date(2025, 11, 2), end=None,
                     owner_person_id=None, contract="prepaid"))
    hands.append(dict(imsi=unk_imsi, imei=make_imei(rng, tacs[1]), first_seen=date(2025, 11, 2), last_seen=None))
    w.subscriptions = pd.concat([w.subscriptions, pd.DataFrame(subs)], ignore_index=True)
    w.handsets = pd.concat([w.handsets, pd.DataFrame(hands)], ignore_index=True)

    # ----- the front company and its nominee director
    comp = w.companies
    hh = int(w.addresses.loc[w.addresses.zone == "HAVENHUIS", "address_id"].iloc[0])
    reg = str(int(comp.register_number.astype(int).max()) + 4127)
    front = dict(register_number=reg, name="Kreekhof Fresh Trading B.V.", legal_form="B.V.",
                 former_name="Kreekhof Holding B.V.", founded=date(2025, 10, 14), dissolved=None,
                 activity_code="4631", address_id=hh, key="FRONT", kind="other")
    w.companies = pd.concat([comp, pd.DataFrame([front])], ignore_index=True)
    s.front_company = reg
    # the legitimate banana importer (red herring) gets a long history
    legit = w.companies[w.companies.name.str.contains("Groenten en Fruit")].index[0]
    w.companies.at[legit, "name"] = "Duinrand Groenten en Fruit B.V."
    w.companies.at[legit, "founded"] = date(1998, 4, 1)
    w.companies.at[legit, "key"] = "LEGIT"
    # snack bar of the red herring
    snack = w.companies[w.companies.activity_code == "5610"].index[0]
    w.companies.at[snack, "name"] = "Getij Cafetaria"
    w.companies.at[snack, "legal_form"] = "Eenmanszaak"
    w.companies.at[snack, "key"] = "SNACK"
    # rental company for vans
    rent = w.companies[w.companies.activity_code == "7711"].index[0]
    w.companies.at[rent, "name"] = "Rietland Verhuur B.V."
    w.companies.at[rent, "key"] = "RENTAL"
    s.rental_company = str(w.companies.at[rent, "register_number"])

    for key in ("LEGIT", "SNACK", "RENTAL"):
        reg_k = w.companies.loc[w.companies.key == key, "register_number"].iloc[0]
        if (w.accounts.holder_id == reg_k).sum() == 0:
            w.accounts = pd.concat([w.accounts, pd.DataFrame([dict(iban=w._new_iban("B"), bank="B", holder_type="company",
                                    holder_id=reg_k, opened=date(2012, 5, 1), closed=None)])], ignore_index=True)

    # officers: every company gets 1-2 officers; the nominee sits on many boards, mostly at Havenhuis
    _build_officers(w, s, rng)

    # ----- bank account of the front company
    iban = w._new_iban("A")
    w.accounts = pd.concat([w.accounts, pd.DataFrame([dict(iban=iban, bank="A", holder_type="company",
                                                            holder_id=reg, opened=date(2025, 11, 3), closed=None)])],
                           ignore_index=True)
    s.front_iban = iban

    # ----- vehicles: lead car registered to the front company, trucker's own car, rental vans
    lead = w._new_plate()
    s.lead_car = lead
    vans = {}
    van_rows = [dict(plate=lead, make="Saro", model="SUV 7", colour="black", vehicle_type="passenger car",
                     keeper_type="company", keeper_id=reg, keeper_since=date(2025, 12, 9),
                     first_registration=date(2023, 6, 1))]
    for d in SHIPMENT_DATES + [RECON_NIGHT]:
        p = w._new_plate()
        vans[d] = p
        van_rows.append(dict(plate=p, make="Moltz", model=str(rng.choice(["Cargo", "Cargo L"])), colour="white",
                             vehicle_type="van", keeper_type="company", keeper_id=s.rental_company,
                             keeper_since=date(int(rng.integers(2023, 2026)), int(rng.integers(1, 13)), 1),
                             first_registration=date(2023, 1, 1)))
    s.rental_vans = vans
    w.vehicles = pd.concat([w.vehicles, pd.DataFrame(van_rows)], ignore_index=True)
    s.trk_car = str(w.vehicles.loc[(w.vehicles.keeper_id == s.cast["TRK"]), "plate"].iloc[0])

    # ----- the stash: a storage unit in De Slikken that is no company's registered address
    used_addr = set(w.companies.address_id)
    free = w.addresses[(w.addresses.zone == "SLIKKEN") & (~w.addresses.address_id.isin(used_addr))]
    s.stash_address = int(free.address_id.iloc[5])

    # ----- night operations
    for d in SHIPMENT_DATES:
        nxt = d + timedelta(days=1)
        start = datetime.combine(nxt, time(1, 40)) + timedelta(minutes=int(rng.integers(-15, 20)))
        s.ops.append(dict(kind="rip", date=d, start=start, end=start + timedelta(minutes=int(rng.integers(70, 95))),
                          van=vans[d]))
    st = datetime(2026, 3, 29, 1, 35)
    s.ops.append(dict(kind="recon", date=RECON_NIGHT, start=st, end=datetime(2026, 3, 29, 3, 25), van=vans[RECON_NIGHT]))

    s.truth = dict(
        cast=s.cast, prepaid=[p[0] for p in s.prepaid], prepaid_handsets=h, unknown_prepaid=unk,
        front_company=reg, front_iban=iban, lead_car=lead, trk_car=s.trk_car,
        rental_vans={str(k): v for k, v in vans.items()}, stash_address=s.stash_address,
        shipment_dates=[str(d) for d in SHIPMENT_DATES], recon_night=str(RECON_NIGHT), arrest=str(ARREST_DATE),
    )
    return s


def _ensure_personal_assets(w: World, s: Story, rng):
    for role in ("ORG", "TRK", "DRV", "PLN", "WHS", "RH_SNACK", "RH_NIGHT", "RH_SWAP", "NOM"):
        pid = s.cast[role]
        subs = w.subscriptions
        mine = subs[(subs.owner_person_id == pid) & (subs.contract == "postpaid")]
        if mine.empty:
            prov = {"ORG": "A", "TRK": "C", "DRV": "A", "WHS": "C"}.get(role, "A")
            num = w._new_number()
            w._imsi_counter[prov] += 313
            imsi = w._mnc[prov] + f"{w._imsi_counter[prov]:010d}"
            w.subscriptions = pd.concat([subs, pd.DataFrame([dict(msisdn=num, imsi=imsi, provider=prov,
                                         start=date(2019, 5, 1), end=None, owner_person_id=pid, contract="postpaid")])],
                                        ignore_index=True)
            w.handsets = pd.concat([w.handsets, pd.DataFrame([dict(imsi=imsi, imei=make_imei(rng, "99011870"),
                                    first_seen=date(2024, 2, 1), last_seen=None)])], ignore_index=True)
        if role in ("ORG", "TRK", "DRV", "RH_NIGHT", "WHS", "PLN") and (w.vehicles.keeper_id == pid).sum() == 0:
            w.vehicles = pd.concat([w.vehicles, pd.DataFrame([dict(
                plate=w._new_plate(), make="Vanta", model="Civo", colour="grey", vehicle_type="passenger car",
                keeper_type="person", keeper_id=pid, keeper_since=date(2021, 3, 1), first_registration=date(2016, 3, 1))])],
                ignore_index=True)
        if role in ("ORG", "TRK", "DRV", "PLN", "WHS", "RH_SNACK", "NOM") and (w.accounts.holder_id == pid).sum() == 0:
            bank = "B" if role in ("TRK", "WHS") else "A"
            w.accounts = pd.concat([w.accounts, pd.DataFrame([dict(iban=w._new_iban(bank), bank=bank, holder_type="person",
                                    holder_id=pid, opened=date(2015, 1, 1), closed=None)])], ignore_index=True)


def _build_officers(w: World, s: Story, rng):
    rows = []
    adults = w.persons[w.persons.date_of_birth < date(2000, 1, 1)].person_id.to_numpy()
    hh = int(w.addresses.loc[w.addresses.zone == "HAVENHUIS", "address_id"].iloc[0])
    nominee = s.cast["NOM"]
    for c in w.companies.itertuples():
        start = c.founded
        if c.key == "FRONT":
            rows.append(dict(register_number=c.register_number, person_id=nominee, role="director",
                             start=date(2025, 10, 14), end=None))
            rows.append(dict(register_number=c.register_number, person_id=s.cast["ORG"], role="director",
                             start=date(2025, 10, 14), end=date(2025, 11, 30)))
            continue
        if c.key == "SNACK":
            rows.append(dict(register_number=c.register_number, person_id=s.cast["RH_SNACK"], role="owner",
                             start=c.founded, end=None))
            continue
        n = 1 if c.legal_form == "Eenmanszaak" else int(rng.integers(1, 3))
        for _ in range(n):
            rows.append(dict(register_number=c.register_number, person_id=str(rng.choice(adults)),
                             role="owner" if c.legal_form == "Eenmanszaak" else "director", start=start,
                             end=None if rng.random() > 0.1 else start + timedelta(days=int(rng.integers(100, 2000)))))
        if c.address_id == hh and rng.random() < 0.5 and c.legal_form != "Eenmanszaak":
            rows.append(dict(register_number=c.register_number, person_id=nominee, role="director",
                             start=max(c.founded, date(2019, 1, 1)), end=None))
    off = pd.DataFrame(rows)
    off.loc[off.end.notna() & (off.end.apply(lambda d: d is not None and d > date(2026, 6, 30))), "end"] = None
    w.officers = off
