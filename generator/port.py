"""Port and logistics: vessel calls, AIS, manifests, terminal events, gate, weighbridge."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta

import numpy as np
import pandas as pd

from .common import ZONES, jitter, local_to_utc, make_container, rng_for
from .story import SHIPMENT_DATES, Story
from .world import World

SERVICES = [
    # name, weekday (0=Mon), terminal, ports of loading (UN/LOCODE, country), boxes, vessels
    ("WCSA", 3, "VCT", [("ECGYE", "EC"), ("ECPBO", "EC"), ("PECLL", "PE"), ("COBUN", "CO")], (55, 80),
     ["Atlantic Merit", "Pacific Harmony", "Cordillera Star", "Andes Trader", "Humboldt Bay", "Rio Coral"]),
    ("ECSA", 1, "VCT", [("BRSSZ", "BR"), ("BRPNG", "BR"), ("UYMVD", "UY")], (55, 80),
     ["Southern Cross", "Serra Azul", "Atlantic Dawn", "Plata Express"]),
    ("CARIB", 4, "VCT", [("CRMOB", "CR"), ("COCTG", "CO"), ("SRPBM", "SR"), ("DOCAU", "DO")], (40, 65),
     ["Caribe Spirit", "Isla Verde", "Coral Wind"]),
    ("WAF", 0, "VCT", [("CIABJ", "CI"), ("GHTEM", "GH"), ("TGLFW", "TG")], (40, 60),
     ["Gulf Pioneer", "Ivory Coast Line", "Volta Bridge"]),
    ("ASIA1", 2, "VCT", [("CNSHA", "CN"), ("SGSIN", "SG"), ("KRPUS", "KR")], (70, 95),
     ["Orient Pearl", "Eastern Promise", "Lotus Bay", "Jade Horizon", "Silk Meridian", "Golden Strait"]),
    ("ASIA2", 5, "VCT", [("CNNGB", "CN"), ("VNSGN", "VN"), ("MYPKG", "MY")], (60, 90),
     ["Pearl River", "Mekong Light", "Straits Bridge", "Ocean Lantern", "Bamboo Breeze"]),
    ("MED", 0, "VCT", [("ESALG", "ES"), ("ESVLC", "ES"), ("ITGOA", "IT")], (25, 40), ["Iberian Feeder", "Levante"]),
    ("MED", 3, "VCT", [("ESALG", "ES"), ("MAPTM", "MA"), ("PTSIE", "PT")], (25, 40), ["Tarifa", "Atlas Feeder"]),
    ("NORTH", 1, "VCT", [("GBFXT", "GB"), ("DEHAM", "DE")], (20, 35), ["North Link", "Elbe Shuttle"]),
    ("NORTH", 2, "VCT", [("SEGOT", "SE"), ("DKAAR", "DK")], (20, 35), ["Kattegat", "Skagen Runner"]),
    ("NORTH", 4, "VCT", [("GBFXT", "GB"), ("IEDUB", "IE")], (20, 35), ["Celtic Link", "Thames Shuttle"]),
    ("NORTH", 6, "VCT", [("PLGDN", "PL"), ("FIHEL", "FI")], (20, 35), ["Baltic Link", "Gdansk Express"]),
    ("FRUIT1", 1, "FRUIT", [("CRMOB", "CR"), ("ECGYE", "EC")], (30, 45), ["Frio Atlantico", "Polar Ecuador"]),
    ("FRUIT2", 5, "FRUIT", [("ZACPT", "ZA"), ("CLSAI", "CL")], (30, 45), ["Cape Reefer", "Frio Chile"]),
]

GOODS = {
    "EC": [("FRESH BANANAS CAVENDISH", "080390", "45R1", 0.55), ("FROZEN SHRIMP (VANNAMEI)", "030617", "45R1", 0.15),
           ("CANNED TUNA", "160414", "22G1", 0.10), ("CUT ROSES", "060311", "45R1", 0.10), ("COCOA BEANS", "180100", "22G1", 0.10)],
    "PE": [("FRESH AVOCADOS", "080440", "45R1", 0.4), ("FRESH GRAPES", "080610", "45R1", 0.3), ("FISHMEAL", "230120", "22G1", 0.3)],
    "CO": [("FRESH BANANAS", "080390", "45R1", 0.45), ("GREEN COFFEE BEANS", "090111", "22G1", 0.35), ("CUT FLOWERS", "060319", "45R1", 0.2)],
    "BR": [("ORANGE JUICE FROZEN", "200911", "45R1", 0.25), ("COFFEE", "090111", "22G1", 0.25), ("FROZEN CHICKEN", "020714", "45R1", 0.2),
           ("GRANITE SLABS", "680293", "22G1", 0.15), ("AUTO PARTS", "870899", "45G1", 0.15)],
    "UY": [("FROZEN BEEF", "020230", "45R1", 0.6), ("WOOD PULP", "470329", "22G1", 0.4)],
    "CR": [("FRESH PINEAPPLES", "080430", "45R1", 0.5), ("FRESH BANANAS", "080390", "45R1", 0.4), ("MEDICAL DEVICES", "901839", "22G1", 0.1)],
    "SR": [("FROZEN FISH", "030389", "45R1", 0.5), ("RICE", "100630", "22G1", 0.3), ("TIMBER", "440729", "40G1", 0.2)],
    "DO": [("FRESH BANANAS ORGANIC", "080390", "45R1", 0.5), ("CIGARS", "240210", "22G1", 0.2), ("COCOA", "180100", "22G1", 0.3)],
    "CI": [("COCOA BEANS", "180100", "22G1", 0.6), ("CASHEW NUTS IN SHELL", "080131", "22G1", 0.3), ("RUBBER", "400122", "22G1", 0.1)],
    "GH": [("COCOA BEANS", "180100", "22G1", 0.5), ("SHEA BUTTER", "151590", "22G1", 0.2), ("FRESH PINEAPPLES", "080430", "45R1", 0.3)],
    "TG": [("COTTON", "520100", "22G1", 0.5), ("EMPTY CONTAINER", "000000", "22G1", 0.5)],
    "CN": [("FURNITURE", "940360", "45G1", 0.2), ("LED LAMPS", "853950", "45G1", 0.2), ("MOBILE PHONES", "851713", "22G1", 0.1),
           ("TEXTILES", "610910", "45G1", 0.2), ("BICYCLE PARTS", "871499", "45G1", 0.15), ("TILES", "690721", "22G1", 0.15)],
    "SG": [("ELECTRONIC COMPONENTS", "854231", "22G1", 0.5), ("CHEMICALS", "382499", "22G1", 0.5)],
    "KR": [("CAR TYRES", "401110", "45G1", 0.5), ("STEEL COILS", "720839", "22G1", 0.5)],
    "VN": [("FOOTWEAR", "640399", "45G1", 0.4), ("FURNITURE", "940360", "45G1", 0.4), ("FROZEN PANGASIUS", "030462", "45R1", 0.2)],
    "MY": [("PALM OIL DERIVATIVES", "151190", "22G1", 0.5), ("RUBBER GLOVES", "401519", "22G1", 0.5)],
    "ES": [("FRESH CITRUS", "080510", "45R1", 0.4), ("OLIVE OIL", "150910", "22G1", 0.3), ("WINE", "220421", "22G1", 0.3)],
    "IT": [("PASTA", "190219", "22G1", 0.4), ("MACHINERY PARTS", "847990", "22G1", 0.6)],
    "MA": [("FRESH TOMATOES", "070200", "45R1", 0.5), ("SARDINES CANNED", "160413", "22G1", 0.5)],
    "PT": [("CORK", "450390", "22G1", 0.5), ("PAPER", "480256", "22G1", 0.5)],
    "GB": [("WHISKY", "220830", "22G1", 0.3), ("MACHINERY", "847989", "22G1", 0.4), ("EMPTY CONTAINER", "000000", "22G1", 0.3)],
    "DE": [("CHEMICALS", "382499", "22G1", 0.5), ("CAR PARTS", "870899", "45G1", 0.5)],
    "SE": [("PAPER", "480256", "22G1", 0.6), ("STEEL", "720839", "22G1", 0.4)],
    "DK": [("FROZEN PORK", "020329", "45R1", 0.6), ("WIND TURBINE PARTS", "850300", "40G1", 0.4)],
    "IE": [("DAIRY PRODUCTS", "040690", "45R1", 0.6), ("PHARMACEUTICALS", "300490", "22G1", 0.4)],
    "PL": [("FURNITURE", "940360", "45G1", 0.6), ("FROZEN BERRIES", "081120", "45R1", 0.4)],
    "FI": [("PAPER", "480256", "22G1", 0.7), ("TIMBER", "440729", "40G1", 0.3)],
    "ZA": [("FRESH CITRUS", "080510", "45R1", 0.7), ("WINE", "220421", "22G1", 0.3)],
    "CL": [("FRESH GRAPES", "080610", "45R1", 0.4), ("FRESH APPLES", "080810", "45R1", 0.3), ("WINE", "220421", "22G1", 0.3)],
}
TARE = {"22G1": 2200, "45G1": 3900, "40G1": 3750, "45R1": 4600}

SHIPPER_PREFIX = {
    "EC": ["Exportadora", "Frutas", "Agricola", "Comercializadora"], "PE": ["Agroexport", "Pesquera"],
    "CO": ["Comercial", "Bananera", "Cafe"], "BR": ["Comercio", "Exportacao"], "UY": ["Frigorifico"],
    "CR": ["Frutas", "Agroindustrial"], "SR": ["Handelmaatschappij"], "DO": ["Exportadora"],
    "CI": ["Societe", "Cacao"], "GH": ["Ventures", "Agro"], "TG": ["Societe"], "CN": ["Trading", "Industrial"],
    "SG": ["Pte"], "KR": ["Industries"], "VN": ["Manufacturing"], "MY": ["Sdn Bhd"], "ES": ["Exportaciones"],
    "IT": ["Industrie"], "MA": ["Societe"], "PT": ["Exportadora"], "GB": ["Ltd"], "DE": ["GmbH"], "SE": ["AB"],
    "DK": ["ApS"], "IE": ["Ltd"], "PL": ["Sp. z o.o."], "FI": ["Oy"], "ZA": ["Pty"], "CL": ["Exportadora"],
}
SHIPPER_WORDS = ["Rio Verde", "del Pacifico", "Sol Andino", "Costa Dorada", "Valle Alto", "Nueva Esperanza",
                 "Horizonte", "Las Palmas", "Golden Field", "Blue River", "Sunrise", "Evergreen", "Northstar",
                 "Silver Line", "Harbour Star", "Green Valley", "Tropical", "Primavera", "Brisa Marina", "El Puerto"]


def _shipper_name(rng, country):
    pre = str(rng.choice(SHIPPER_PREFIX[country]))
    word = str(rng.choice(SHIPPER_WORDS))
    if pre in ("Ltd", "GmbH", "AB", "ApS", "Oy", "Pty", "Pte", "Sdn Bhd", "Sp. z o.o.", "Industries",
               "Manufacturing", "Trading", "Industrial", "Ventures", "Agro"):
        return f"{word} {pre}"
    return f"{pre} {word}"


def imo_number(rng):
    d = [int(x) for x in rng.integers(1, 10, 6)]
    d[0] = int(rng.integers(9, 10))
    check = sum(x * w for x, w in zip(d, [7, 6, 5, 4, 3, 2])) % 10
    return "".join(map(str, d)) + str(check)


def name_variant(rng, name: str) -> str:
    """How a company name ends up typed in shipping documents."""
    r = rng.random()
    if r < 0.45:
        return name
    if r < 0.6:
        return name.upper()
    if r < 0.72:
        return name.replace(" B.V.", " BV")
    if r < 0.8:
        return name.replace(" B.V.", "")
    if r < 0.88:
        return name.upper().replace(" B.V.", " B.V").replace("&", "AND")
    if r < 0.94:
        # a typo
        i = int(rng.integers(2, max(3, len(name) - 4)))
        return name[:i] + name[i + 1] + name[i] + name[i + 2:]
    return name.replace(" B.V.", " B.V. (VELDHAVEN)")


def build_port(w: World, s: Story):
    rng = rng_for("port")
    # ----------------------------------------------------------------- vessels and calls
    vessels = {}
    calls = []
    call_id = 26_000
    for svc, wd, term, pols, (lo, hi), names in SERVICES:
        for n in names:
            if n not in vessels:
                vessels[n] = dict(imo=imo_number(rng), mmsi=str(int(rng.integers(201_000_000, 775_999_999))))
        d = date(2026, 1, 1)
        while d.weekday() != wd:
            d += timedelta(days=1)
        k = int(rng.integers(0, len(names)))
        while d < date(2026, 7, 1):
            vname = names[k % len(names)]
            k += 1
            call_id += 1
            planned = datetime.combine(d, time(int(rng.integers(4, 9)), int(rng.choice([0, 15, 30, 45]))))
            delay = timedelta(minutes=float(rng.normal(90, 240)))
            if svc == "WCSA" and d in SHIPMENT_DATES:
                delay = timedelta(minutes=float(rng.integers(30, 150)))
            ata = planned + delay
            eta_first = planned - timedelta(minutes=float(rng.normal(0, 600)))
            stay = timedelta(hours=float(rng.uniform(14, 34) if lo > 30 else rng.uniform(8, 16)))
            prev = ";".join(p for p, _ in pols)
            calls.append(dict(call_id=f"C{call_id}", vessel=vname, imo=vessels[vname]["imo"], mmsi=vessels[vname]["mmsi"],
                              service=svc, voyage=f"{svc[:2]}{d.isocalendar()[1]:02d}{'N' if wd % 2 else 'E'}",
                              previous_ports=prev, terminal=term, quay="Q1" if (term == "VCT" and k % 2) else ("Q2" if term == "VCT" else "FK"),
                              eta_first=eta_first.replace(second=0, microsecond=0), eta_last=(ata - timedelta(minutes=float(abs(rng.normal(20, 30))))).replace(second=0, microsecond=0),
                              ata=ata.replace(second=0, microsecond=0), atd=(ata + stay).replace(second=0, microsecond=0),
                              x_pols=pols, x_boxes=(lo, hi), x_date=d))
            d += timedelta(days=7)
    calls = pd.DataFrame(calls).sort_values("ata").reset_index(drop=True)

    # ----------------------------------------------------------------- consignees and shippers
    comp = w.companies
    importers = comp[comp.activity_code.isin(["4631", "4690", "4638", "5629", "4941", "5229", "4120", "4511"]) &
                     (comp.key.isin(["", "LEGIT"]))]
    importers = importers[importers.dissolved.isna()]
    imp_names = importers.name.tolist()
    imp_regs = importers.register_number.tolist()
    legit_name = comp.loc[comp.key == "LEGIT", "name"].iloc[0]
    front_name = comp.loc[comp.key == "FRONT", "name"].iloc[0]
    shippers = {}
    for c, _ in [(c, None) for c in SHIPPER_PREFIX]:
        shippers[c] = sorted({_shipper_name(rng, c) for _ in range(8)})
    front_shipper = "Frutas del Pacifico"

    # ----------------------------------------------------------------- containers (manifest lines)
    rows = []
    used = set()
    bl = 400_000
    contaminated = []
    for call in calls.itertuples():
        n = int(rng.integers(*call.x_boxes))
        is_ship = call.service == "WCSA" and call.x_date in SHIPMENT_DATES
        cover_weeks = {date(2026, 1, 22), date(2026, 2, 26), date(2026, 4, 30), date(2026, 6, 11)}
        is_cover = call.service == "WCSA" and call.x_date in cover_weeks
        special = []
        if is_ship:
            k = 2 if call.x_date in (SHIPMENT_DATES[1], SHIPMENT_DATES[4]) else 1
            special = [("FRONT", True)] * k
        elif is_cover:
            special = [("FRONT", False)]
        if call.service in ("WCSA", "FRUIT1", "CARIB"):
            special += [("LEGIT", False)] * int(rng.integers(2, 5))
        for i in range(n):
            pol, country = call.x_pols[int(rng.integers(0, len(call.x_pols)))]
            goods = GOODS[country]
            gi = int(rng.choice(len(goods), p=np.array([g[3] for g in goods]) / sum(g[3] for g in goods)))
            desc, hs, ctype, _ = goods[gi]
            consignee_reg = str(rng.choice(imp_regs))
            consignee = imp_names[imp_regs.index(consignee_reg)]
            shipper = str(rng.choice(shippers[country]))
            flag = None
            if i < len(special):
                who, cont = special[i]
                pol, country = ("ECGYE", "EC") if who == "FRONT" or rng.random() < 0.6 else ("ECPBO", "EC")
                if call.service == "CARIB":
                    pol, country = "CRMOB", "CR"
                if call.service == "FRUIT1":
                    pol, country = call.x_pols[0]
                desc, hs, ctype = "FRESH BANANAS CAVENDISH", "080390", "45R1"
                if who == "FRONT":
                    consignee, consignee_reg, shipper = front_name, s.front_company, front_shipper
                    flag = "contaminated" if cont else "cover"
                else:
                    consignee = legit_name
                    consignee_reg = comp.loc[comp.key == "LEGIT", "register_number"].iloc[0]
                    shipper = "Exportadora Valle Alto"
                    flag = "legit_banana"
            while True:
                cn = make_container(rng)
                if cn not in used:
                    used.add(cn)
                    break
            if i % int(rng.integers(1, 4)) == 0:
                bl += int(rng.integers(1, 30))
            net = {"22G1": rng.uniform(8000, 21000), "45G1": rng.uniform(5000, 16000),
                   "40G1": rng.uniform(9000, 24000), "45R1": rng.uniform(18000, 22500)}[ctype]
            if hs == "000000":
                net = 0
                desc = "EMPTY CONTAINER"
            declared = round(net + TARE[ctype], -1)
            rows.append(dict(container=cn, bill_of_lading=f"VLD{bl:08d}", call_id=call.call_id, vessel=call.vessel,
                             voyage=call.voyage, shipper=shipper, consignee=name_variant(rng, consignee),
                             consignee_register=consignee_reg, notify_party="SAME AS CONSIGNEE" if rng.random() < 0.6 else
                             name_variant(rng, str(rng.choice(imp_names))), origin_country=country, port_of_loading=pol,
                             goods_description=desc, hs_code=hs, container_type=ctype, declared_gross_kg=declared,
                             seal=f"{''.join(rng.choice(list('ABCDEFGHKLMNPRSTUVWXYZ'), 2))}{int(rng.integers(100000, 999999))}",
                             terminal=call.terminal, x_flag=flag, x_ata=call.ata, x_atd=call.atd, x_date=call.x_date))
            if flag == "contaminated":
                contaminated.append(cn)
    man = pd.DataFrame(rows)

    # ----------------------------------------------------------------- terminal events
    ev = []
    eid = 1
    workers = w.workers
    vct = workers[workers.employer == "VCT"]
    crane_ops = vct[vct.role == "crane operator"].badge_id.to_numpy()
    sc_ops = vct[vct.role == "straddle carrier driver"].badge_id.to_numpy()
    planners = vct[vct.role == "planner"].badge_id.to_numpy()
    fruit_ops = workers[(workers.employer == "FRUIT") & (workers.role == "forklift driver")].badge_id.to_numpy()
    badge_of = dict(zip(workers.person_id, workers.badge_id))
    drv_badge = badge_of[s.cast["DRV"]]
    pln_badge = badge_of[s.cast["PLN"]]
    sc_ops = sc_ops[sc_ops != drv_badge]
    w2_reg = comp.loc[comp.key == "W2", "register_number"].iloc[0]
    blocks_dry = [f"A{i:02d}" for i in range(1, 13)] + [f"B{i:02d}" for i in range(1, 9)]
    blocks_reef = [f"R{i:02d}" for i in range(1, 7)]

    def pos(block):
        return f"{block}-{int(rng.integers(1, 30)):02d}-{int(rng.integers(1, 9)):02d}-{int(rng.integers(1, 4))}"

    gate = []
    weigh = []
    hauliers = comp[comp.kind == "haulier"]
    haul_vehicles = w.vehicles[(w.vehicles.keeper_type == "company") & (w.vehicles.keeper_id.isin(hauliers.register_number))]
    haul_names = dict(zip(hauliers.register_number, hauliers.name))
    reefer_haulier = str(haul_vehicles.keeper_id.iloc[0])
    front_truck = haul_vehicles[haul_vehicles.keeper_id == reefer_haulier].plate.iloc[0]
    s.truth["front_haulier"] = haul_names[reefer_haulier]
    s.truth["front_truck"] = front_truck
    s.truth["w2_register"] = w2_reg
    wo = 5_100_000

    def wo_next():
        nonlocal wo
        wo += int(rng.integers(1, 9))
        return f"WO{wo}"

    for r in man.itertuples():
        reefer = r.container_type == "45R1"
        term = r.terminal
        t = r.x_ata + timedelta(minutes=float(rng.uniform(20, (r.x_atd - r.x_ata).total_seconds() / 60 - 30)))
        flag = r.x_flag
        if flag == "contaminated":
            t = datetime.combine(r.x_date, time(int(rng.integers(10, 14)), int(rng.integers(0, 60))))
            t = max(t, r.x_ata + timedelta(minutes=45))
        eq_crane = f"QC{int(rng.integers(1, 7)):02d}" if term == "VCT" else f"MHC{int(rng.integers(1, 3))}"
        rec = lambda e, ts, p, eq, op, w_o, lag=0: ev.append(dict(container=r.container, event=e, timestamp=ts.replace(microsecond=0),
                                                                    position=p, equipment=eq, operator_badge=op, work_order=w_o,
                                                                    logged_at=(ts + timedelta(seconds=float(lag))).replace(microsecond=0),
                                                                    terminal=term))
        rec("discharge", t, f"{r.vessel.upper().replace(' ', '')[:6]}-BAY{int(rng.integers(1, 40)):02d}", eq_crane,
            str(rng.choice(crane_ops)) if term == "VCT" else str(rng.choice(fruit_ops)), wo_next(), rng.exponential(20))
        t2 = t + timedelta(minutes=float(rng.uniform(3, 40)))
        block = str(rng.choice(blocks_reef if reefer else blocks_dry)) if term == "VCT" else f"F{int(rng.integers(1, 5))}"
        if flag == "contaminated":
            block = "R02"
        p1 = pos(block)
        op = str(rng.choice(sc_ops)) if term == "VCT" else str(rng.choice(fruit_ops))
        rec("stack", t2, p1, f"SC{int(rng.integers(1, 41)):02d}" if term == "VCT" else f"FL{int(rng.integers(1, 15)):02d}", op, wo_next(), rng.exponential(30))
        if reefer:
            rec("reefer plug-in", t2 + timedelta(minutes=float(rng.uniform(5, 50))), p1, "", "", "", rng.exponential(120))
        # dwell time
        if flag == "contaminated":
            gate_t = datetime.combine(r.x_date + timedelta(days=1), time(int(rng.integers(6, 9)), int(rng.integers(0, 60))))
        elif flag == "cover":
            gate_t = t2 + timedelta(hours=float(rng.uniform(20, 50)))
        else:
            gate_t = t2 + timedelta(hours=float(rng.lognormal(3.6, 0.6)))
        cur = p1
        # storyline: planner moves the box to the remote reefer block, driver handles it at night
        if flag == "contaminated":
            tp = datetime.combine(r.x_date, time(15, int(rng.integers(5, 55))))
            new = pos("R07")
            rec("position change", tp, new, "TOS", pln_badge, "", 0)
            tm = tp + timedelta(minutes=float(rng.uniform(20, 70)))
            rec("stack move", tm, new, f"SC{int(rng.integers(1, 41)):02d}", str(rng.choice(sc_ops)), wo_next(), rng.exponential(30))
            op_night = next(o for o in s.ops if o["kind"] == "rip" and o["date"] == r.x_date)
            tn = op_night["start"] + timedelta(minutes=float(rng.uniform(5, 15)))
            end_slot = "R07-01-" + new.split("-")[2] + "-1"
            rec("stack move", tn, end_slot, "SC17", drv_badge, "", rng.uniform(1800, 5400))  # logged late, no order
            tb = op_night["end"] - timedelta(minutes=float(rng.uniform(5, 15)))
            rec("stack move", tb, new, "SC17", drv_badge, "", rng.uniform(600, 3000))
            cur = new
        elif rng.random() < 0.02 and term == "VCT":
            tp = t2 + timedelta(hours=float(rng.uniform(1, 20)))
            new = pos(block)
            rec("position change", tp, new, "TOS", str(rng.choice(planners)), "", 0)
            rec("stack move", tp + timedelta(minutes=float(rng.uniform(10, 90))), new, f"SC{int(rng.integers(1, 41)):02d}",
                str(rng.choice(sc_ops)), wo_next(), rng.exponential(30))
            cur = new
        # housekeeping moves
        for _ in range(int(rng.poisson(0.35))):
            th = t2 + (gate_t - t2) * float(rng.uniform(0.1, 0.9))
            new = pos(cur.split("-")[0])
            rec("stack move", th, new, f"SC{int(rng.integers(1, 41)):02d}" if term == "VCT" else f"FL{int(rng.integers(1, 15)):02d}",
                str(rng.choice(sc_ops)) if term == "VCT" else str(rng.choice(fruit_ops)), wo_next(), rng.exponential(30))
            cur = new
        if rng.random() < 0.03 and flag != "contaminated":
            ti = t2 + (gate_t - t2) * float(rng.uniform(0.2, 0.6))
            rec("inspection", ti, "SCAN-1", "SCANNER", "", wo_next(), 0)
            rec("stack move", ti + timedelta(minutes=float(rng.uniform(30, 180))), cur, f"SC{int(rng.integers(1, 41)):02d}",
                str(rng.choice(sc_ops)), wo_next(), 30)
        if reefer:
            rec("reefer plug-out", gate_t - timedelta(minutes=float(rng.uniform(10, 60))), cur, "", "", "", rng.exponential(120))
        if rng.random() < 0.13 and flag is None:
            rec("load", gate_t, f"TRANSHIPMENT", eq_crane, str(rng.choice(crane_ops)) if term == "VCT" else str(rng.choice(fruit_ops)), wo_next(), 20)
            continue
        rec("gate-out", gate_t, "GATE", "", "", wo_next(), rng.exponential(15))
        # gate transaction
        if flag in ("contaminated", "cover"):
            plate, hreg = front_truck, reefer_haulier
            dest = "W2"
        else:
            v = haul_vehicles.iloc[int(rng.integers(0, len(haul_vehicles)))]
            plate, hreg = v.plate, v.keeper_id
            dest = ""
        typed = _typed_plate(rng, plate)
        gate.append(dict(container=r.container, gate_time=gate_t.replace(microsecond=0), terminal=term,
                         lane=int(rng.integers(1, 7)), truck_plate=typed, haulier=haul_names.get(hreg, ""),
                         booking_ref=f"BK{int(rng.integers(10**7, 10**8))}", pin_used=bool(rng.random() < 0.97),
                         x_plate=plate, x_dest=dest))
        # weighbridge
        if r.hs_code != "000000":
            noise = rng.normal(0, 0.012)
            if flag == "legit_banana" and rng.random() < 0.3:
                noise = rng.uniform(0.05, 0.09)   # ice and condensation on wet cargo
            if rng.random() < 0.01:
                noise = rng.choice([-0.3, 0.25, 0.4])  # misdeclared cargo
            weigh.append(dict(container=r.container, weighed_at=(gate_t - timedelta(minutes=float(rng.uniform(2, 10)))).replace(microsecond=0),
                              measured_gross_kg=int(round(r.declared_gross_kg * (1 + noise), -1)), scale=f"WB{int(rng.integers(1, 3))}"))
    ev = pd.DataFrame(ev).sort_values("logged_at").reset_index(drop=True)
    ev.insert(0, "event_id", np.arange(1, len(ev) + 1) + 8_000_000)
    gate = pd.DataFrame(gate).sort_values("gate_time").reset_index(drop=True)
    weigh = pd.DataFrame(weigh).sort_values("weighed_at").reset_index(drop=True)

    s.shipments = [dict(date=d) for d in SHIPMENT_DATES]
    s.truth["contaminated_containers"] = contaminated
    s.truth["front_containers"] = man.loc[man.x_flag.isin(["contaminated", "cover"]), "container"].tolist()

    # ----------------------------------------------------------------- AIS
    ais = _ais(rng, calls)

    calls_out = calls.drop(columns=["x_pols", "x_boxes", "x_date"])
    return dict(vessel_calls=calls_out, manifests=man, terminal_events=ev, gate=gate, weighbridge=weigh, ais=ais)


def _typed_plate(rng, plate):
    r = rng.random()
    if r < 0.55:
        return plate
    if r < 0.75:
        return plate.replace("-", "")
    if r < 0.85:
        return plate.lower()
    if r < 0.95:
        return plate.replace("-", " ")
    return " " + plate + " "


def _ais(rng, calls):
    rows = []
    berth = {"Q1": (52.172, 3.041), "Q2": (52.158, 3.041), "FK": (52.132, 3.051)}
    for c in calls.itertuples():
        mmsi = c.mmsi
        blat, blon = berth[c.quay]
        # approach from the west over six hours, one position every 6-12 minutes
        start = c.ata - timedelta(hours=6)
        t = start
        lat0, lon0 = blat + float(rng.normal(0, 0.05)), blon - 1.2
        while t < c.ata:
            f = (t - start) / (c.ata - start)
            lat = lat0 + (blat - lat0) * f
            lon = lon0 + (blon - lon0) * f
            spd = max(0.5, 13 * (1 - f ** 3) + rng.normal(0, 0.4))
            if not (rng.random() < 0.04):  # occasional missing message
                lat, lon = jitter(rng, lat, lon, 15)
                rows.append(dict(mmsi=mmsi, timestamp_utc=local_to_utc(t.replace(microsecond=0)), lat=round(lat, 5),
                                 lon=round(lon, 5), sog_knots=round(spd, 1), cog=round(90 + rng.normal(0, 4), 1),
                                 nav_status="under way using engine"))
            t += timedelta(minutes=float(rng.uniform(6, 12)))
        t = c.ata
        while t < c.atd:
            lat, lon = jitter(rng, blat, blon, 8)
            rows.append(dict(mmsi=mmsi, timestamp_utc=local_to_utc(t.replace(microsecond=0)), lat=round(lat, 5),
                             lon=round(lon, 5), sog_knots=round(abs(rng.normal(0, 0.1)), 1), cog=round(float(rng.uniform(0, 360)), 1),
                             nav_status="moored"))
            t += timedelta(minutes=float(rng.uniform(25, 40)))
        t = c.atd
        end = c.atd + timedelta(hours=3)
        while t < end:
            f = (t - c.atd) / (end - c.atd)
            lat = blat + float(rng.normal(0, 0.003))
            lon = blon - 0.6 * f
            rows.append(dict(mmsi=mmsi, timestamp_utc=local_to_utc(t.replace(microsecond=0)), lat=round(lat, 5),
                             lon=round(lon, 5), sog_knots=round(min(13, 2 + 14 * f), 1), cog=round(270 + rng.normal(0, 4), 1),
                             nav_status="under way using engine"))
            t += timedelta(minutes=float(rng.uniform(6, 12)))
    return pd.DataFrame(rows).sort_values(["timestamp_utc", "mmsi"]).reset_index(drop=True)
