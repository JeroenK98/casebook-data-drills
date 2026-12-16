"""Money: transactions of two banks, each exported in its own format."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta

import numpy as np
import pandas as pd

from .common import daterange, make_foreign_iban, rng_for
from .story import SHIPMENT_DATES, Story
from .world import World

START, END = date(2026, 1, 1), date(2026, 7, 1)


def build_money(w: World, s: Story):
    rng = rng_for("money")
    acc = w.accounts
    pers_acc = acc[acc.holder_type == "person"].drop_duplicates("holder_id").set_index("holder_id").iban.to_dict()
    comp_acc = acc[acc.holder_type == "company"].drop_duplicates("holder_id").set_index("holder_id").iban.to_dict()
    bank_of = dict(zip(acc.iban, acc.bank))
    pname = {p.person_id: f"{p.first_name[0]}. {p.last_name}" for p in w.persons.itertuples()}
    cname = dict(zip(w.companies.register_number, w.companies.name))
    holder_name = {}
    for r in acc.itertuples():
        holder_name[r.iban] = pname.get(r.holder_id) if r.holder_type == "person" else cname.get(r.holder_id, "")

    comps = w.companies
    def comp_ibans(codes):
        regs = comps[comps.activity_code.isin(codes)].register_number
        return [comp_acc[r] for r in regs if r in comp_acc]

    merchants = comp_ibans(["5610", "5629", "4631", "4638", "4511"])
    landlords = comp_ibans(["6820"])
    utilities = comp_ibans(["4322", "8121"])
    generic_employers = comp_ibans(["4120", "7022", "8010", "4941", "5229", "6920"])
    emp_iban = {k: comp_acc[comps.loc[comps.key == k, "register_number"].iloc[0]] for k in ("VCT", "FRUIT", "W1", "W2", "W3")}
    worker_emp = dict(zip(w.workers.person_id, w.workers.employer))

    tx = []

    def add(ts, frm, to, amount, channel, desc, foreign_name=""):
        tx.append(dict(ts=ts, frm=frm, to=to, amount=round(float(amount), 2), channel=channel, desc=desc, foreign=foreign_name))

    rent_of = {pid: (str(rng.choice(landlords)), float(rng.uniform(650, 1450))) for pid in pers_acc}
    salary_of = {pid: float(rng.uniform(2100, 3900)) for pid in pers_acc}
    employer_of = {pid: emp_iban[worker_emp[pid]] if pid in worker_emp else str(rng.choice(generic_employers)) for pid in pers_acc}
    friends = {pid: [c for c in w.contacts.get(pid, []) if c in pers_acc] for pid in pers_acc}

    for d in daterange(START, END):
        month = f"{d.month:02d}-{d.year}"
        for pid, iban in pers_acc.items():
            if d.day == 24:
                add(datetime.combine(d, time(6, 0)), employer_of[pid], iban, salary_of[pid] * float(rng.uniform(0.97, 1.03)),
                    "transfer", f"SALARIS {month}")
            if d.day == 1:
                l, amt = rent_of[pid]
                add(datetime.combine(d, time(7, int(rng.integers(0, 59)))), iban, l, amt, "direct debit", f"HUUR {month}")
                add(datetime.combine(d, time(8, int(rng.integers(0, 59)))), iban, str(rng.choice(utilities)),
                    float(rng.uniform(80, 220)), "direct debit", f"VOORSCHOT ENERGIE {month}")
            if rng.random() < 0.09:
                add(datetime.combine(d, time(int(rng.integers(8, 21)), int(rng.integers(0, 60)))), iban, str(rng.choice(merchants)),
                    float(rng.lognormal(3.2, 0.8)), "card", "BETAALAUTOMAAT")
            if rng.random() < 0.05:
                add(datetime.combine(d, time(int(rng.integers(8, 22)), int(rng.integers(0, 60)))), iban, "",
                    float(rng.choice([20, 50, 50, 100, 100, 200])), "atm", "GELDOPNAME")
            if rng.random() < 0.02 and friends[pid]:
                add(datetime.combine(d, time(int(rng.integers(8, 23)), int(rng.integers(0, 60)))), iban,
                    pers_acc[str(rng.choice(friends[pid]))], float(rng.choice([10, 15, 20, 25, 35, 50, 75, 100, 150])),
                    "transfer", str(rng.choice(["etentje", "tikkie", "voorschieten", "verjaardag", "huur busje", "kaartjes"])))
        # business to business
        for _ in range(int(rng.poisson(12))):
            a, b = rng.choice(list(comp_acc.values()), 2, replace=False)
            add(datetime.combine(d, time(int(rng.integers(7, 19)), int(rng.integers(0, 60)))), str(a), str(b),
                float(rng.lognormal(7.3, 1.1)), "transfer", f"FACTUUR {int(rng.integers(2026000, 2026999))}")

    # ---------------------------------------------------------------- storyline money
    front = s.front_iban
    shipper_iban = make_foreign_iban(rng, "EC")
    s.truth["shipper_iban"] = shipper_iban
    nominee = pers_acc[s.cast["NOM"]]
    for m in range(1, 7):
        add(datetime(2026, m, 3, 9, 12), front, nominee, 500.0, "transfer", "BESTUURSVERGOEDING")
        hh_landlord = landlords[0]
        add(datetime(2026, m, 1, 7, 3), front, hh_landlord, 145.0, "direct debit", "KANTOORADRES KADEPLEIN 1")
    deposits = []
    for i, d in enumerate(SHIPMENT_DATES):
        # pay the "fruit invoice" to the overseas shipper three weeks before
        pay = d - timedelta(days=int(rng.integers(18, 24)))
        add(datetime.combine(pay, time(10, int(rng.integers(0, 59)))), front, shipper_iban, float(rng.uniform(26000, 34000)),
            "international transfer", f"INV FP-2026-{i + 11:03d} BANANAS", "Frutas del Pacifico")
        # cash comes in just under the reporting threshold, spread over a week
        for k in range(int(rng.integers(3, 6))):
            dd = d + timedelta(days=int(rng.integers(2, 9)))
            amt = float(rng.choice([9500, 9600, 9750, 9800, 9900, 9950, 9450, 9250]))
            ts = datetime.combine(dd, time(int(rng.integers(10, 16)), int(rng.integers(0, 60))))
            add(ts, "", front, amt, "cash deposit", "STORTING CONTANT")
            deposits.append(ts)
        # and leaves fast to the helpers
        base = d + timedelta(days=int(rng.integers(5, 10)))
        add(datetime.combine(base, time(9, int(rng.integers(0, 59)))), front, pers_acc[s.cast["DRV"]], 2500.0, "transfer",
            str(rng.choice(["VOORSCHOT", "LENING", "AUTO"])))
        add(datetime.combine(base, time(9, int(rng.integers(0, 59)))), front, pers_acc[s.cast["PLN"]], float(rng.choice([3750, 3900, 4100])),
            "transfer", f"ADVIESWERK FACT {i + 3:02d}")
        add(datetime.combine(base + timedelta(days=1), time(14, int(rng.integers(0, 59)))), front, pers_acc[s.cast["WHS"]], 1200.0,
            "transfer", "UREN")
        # the trucker deposits cash on his own account
        for k in range(2):
            add(datetime.combine(d + timedelta(days=int(rng.integers(2, 12))), time(int(rng.integers(10, 17)), int(rng.integers(0, 60)))),
                "", pers_acc[s.cast["TRK"]], float(rng.choice([2000, 2500, 3000, 4500, 4900])), "cash deposit", "STORTING CONTANT")
        # some of it goes out again as "car" payments to a second-hand car dealer
        dealer = comp_ibans(["4511"])[0]
        add(datetime.combine(d + timedelta(days=12), time(11, 5)), front, dealer, float(rng.uniform(14000, 19000)), "transfer", "AANBETALING VOERTUIG")
    # cover sales: the front sells bananas to a few wholesalers, so the account looks alive
    whs = comp_ibans(["4631", "4638"])[:4]
    for m in range(1, 7):
        for _ in range(3):
            add(datetime(2026, m, int(rng.integers(2, 27)), int(rng.integers(9, 16)), int(rng.integers(0, 60))),
                str(rng.choice(whs)), front, float(rng.uniform(2500, 7000)), "transfer", f"FACT KFT-{m:02d}{int(rng.integers(10, 99))}")
    # red herring: the snack bar deposits its weekly cash takings, often close to the threshold
    snack = comp_acc[w.companies.loc[w.companies.key == "SNACK", "register_number"].iloc[0]]
    for d in daterange(START, END):
        if d.weekday() == 0:
            add(datetime.combine(d, time(int(rng.integers(9, 12)), int(rng.integers(0, 60)))), "", snack,
                float(np.clip(rng.normal(8200, 1100), 4000, 9990) // 5 * 5), "cash deposit", "STORTING CONTANT")
        if rng.random() < 0.9:
            add(datetime.combine(d, time(22, 0)), "", snack, float(rng.uniform(300, 900)), "card settlement", "PIN OMZET")
    # a reversal now and then
    for i in rng.choice(len(tx), 40, replace=False):
        t = tx[int(i)]
        if t["frm"] and t["to"]:
            add(t["ts"] + timedelta(days=int(rng.integers(1, 4))), t["to"], t["frm"], t["amount"], "reversal", "STORNO " + t["desc"])

    df = pd.DataFrame(tx).sort_values("ts").reset_index(drop=True)
    df["transaction_id"] = [f"TX{n:08d}" for n in range(1, len(df) + 1)]
    df["ts"] = pd.to_datetime(df.ts).dt.floor("s")
    s.truth["front_cash_deposits"] = len(deposits)

    # ---------------------------------------------------------------- export: bank A (clean, one row per transaction)
    in_a = df.frm.map(bank_of).eq("A") | df.to.map(bank_of).eq("A")
    a = df[in_a].copy()
    bank_a = pd.DataFrame(dict(transaction_id=a.transaction_id, timestamp=a.ts, from_iban=a.frm.replace("", None),
                               to_iban=a.to.replace("", None), amount_eur=a.amount, channel=a.channel, description=a.desc,
                               from_name=a.frm.map(holder_name).fillna(a.foreign.where(a.frm.eq(shipper_iban), None)),
                               to_name=a.to.map(holder_name).fillna(a.foreign.where(a.to.eq(shipper_iban), None))))
    # ---------------------------------------------------------------- export: bank B (statement lines per own account)
    rows = []
    for r in df.itertuples():
        for own, other, side in ((r.frm, r.to, "Af"), (r.to, r.frm, "Bij")):
            if own and bank_of.get(own) == "B":
                rows.append(dict(Datum=r.ts.strftime("%d-%m-%Y"), Tijd=r.ts.strftime("%H:%M"), Rekening=own,
                                 Tegenrekening=other or "", Naam_tegenpartij=holder_name.get(other, r.foreign) if other else "",
                                 Af_Bij=side, Bedrag=f"{r.amount:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
                                 Mutatiesoort={"card": "Betaalautomaat", "atm": "Geldautomaat", "transfer": "Overschrijving",
                                               "direct debit": "Incasso", "cash deposit": "Storting", "reversal": "Storno",
                                               "card settlement": "Verzamelbetaling", "international transfer": "Buitenland"}[r.channel],
                                 Omschrijving=r.desc, Referentie=r.transaction_id))
    bank_b = pd.DataFrame(rows)
    return dict(all=df, bank_a=bank_a, bank_b=bank_b)
