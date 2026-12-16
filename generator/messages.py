"""Chat exports from four seized phones, in two app formats.

"Kwik" exports plain text:   [dd-mm-yyyy, HH:MM:SS] Name: message
"Relay" exports JSON:        {"chats": [...], "messages": [{id, chat_id, sender, timestamp_ms, type, body, forwarded}]}

The text mixes Dutch and some English, slang, emoji and code words. Storyline messages sit
among ordinary chatter. One device keeps its clock in UTC instead of local time.
"""
from __future__ import annotations

import json
from datetime import date, datetime, time, timedelta

import numpy as np
import pandas as pd

from .common import daterange, local_to_utc, rng_for
from .story import ARREST_DATE, SHIPMENT_DATES, Story
from .world import World

START = date(2026, 4, 1)
END = ARREST_DATE

SMALLTALK = {
    "football": [
        "zag je die goal gister?", "wat een wedstrijd man", "scheids was echt blind", "zaterdag kijken bij jou?",
        "die spits moet weg", "3-1 wtf", "heb je kaarten voor zondag", "nooit meer penalty laten nemen door hem",
        "kampioen worden we toch niet", "ga je mee naar de kroeg voor de wedstrijd", "wie speelt er eigenlijk morgen",
    ],
    "food": [
        "eten we vanavond?", "pizza of chinees", "ik haal wel shoarma", "heb jij nog melk gehaald", "vergeet het brood niet",
        "neem jij de boodschappen mee", "zin in friet", "bbq zaterdag?", "ik kook wel", "wat eten we",
    ],
    "family": [
        "kan jij de kleine ophalen?", "moeder belde, verjaardag zondag", "ben om 6 uur thuis", "auto moet naar de garage",
        "heb je de rekening van de tandarts betaald", "ze slaapt eindelijk", "hoe laat ben je thuis", "lief van je",
        "ik ben moe vandaag", "zie je straks", "tuin moet nog gedaan worden", "zus komt vrijdag eten",
    ],
    "work": [
        "dienst zat weer vol", "baas zeurt weer", "ben te laat, file op de ring", "kan jij mijn dienst dinsdag doen?",
        "rooster is weer veranderd", "pauze?", "koffie bij de kantine", "kraan 4 ligt weer stil", "ik ga eerder weg vandaag",
        "regen de hele dienst", "nieuwe collega is wel oke",
    ],
    "misc": [
        "haha", "lol", "😂😂", "👍", "ok", "top", "is goed", "kom eraan", "ben er over 10 min", "bel je zo", "gezien?",
        "check je mail", "ff bellen?", "hahaha nee", "nice", "thanks bro", "no worries", "see you", "omg", "serieus?",
        "ik slaap al bijna", "morgen verder", "👊", "🙏", "goed weekend", "jij ook",
    ],
}


class Chat:
    def __init__(self, chat_id, title, members):
        self.chat_id = chat_id
        self.title = title
        self.members = members  # list of (display name on this device, number or None for owner)
        self.msgs = []           # (local_dt, sender_name, body, kind, forwarded)

    def say(self, t, who, body, kind="text", fwd=False):
        self.msgs.append((t.replace(microsecond=0), who, body, kind, fwd))


def _chatter(rng, chat, names, start, end, per_day, topics):
    for d in daterange(start, end):
        for _ in range(int(rng.poisson(per_day))):
            t = datetime.combine(d, time(int(rng.integers(7, 23)), int(rng.integers(0, 60)), int(rng.integers(0, 60))))
            topic = str(rng.choice(topics))
            for k in range(int(rng.integers(1, 5))):
                who = names[k % len(names)] if rng.random() < 0.8 else str(rng.choice(names))
                body = str(rng.choice(SMALLTALK[topic] if k == 0 else SMALLTALK[topic] + SMALLTALK["misc"]))
                if rng.random() < 0.02:
                    chat.say(t, who, "", "deleted")
                elif rng.random() < 0.03:
                    chat.say(t, who, "<image>", "image")
                else:
                    chat.say(t, who, body)
                t += timedelta(seconds=float(rng.uniform(10, 400)))


def build_messages(w: World, s: Story, port: dict):
    rng = rng_for("messages")
    persons = w.persons.set_index("person_id")
    subs = w.subscriptions
    main = {}
    for r in subs[subs.contract == "postpaid"].sort_values("start").itertuples():
        main.setdefault(r.owner_person_id, r.msisdn)
    first = lambda role: persons.loc[s.cast[role]].first_name
    num = lambda role: main[s.cast[role]]
    p4 = s.prepaid[3][0]
    p3 = s.prepaid[2][0]
    cont = s.truth["contaminated_containers"]
    man = port["manifests"].set_index("container")
    # containers of the last three shipments, by date
    by_date = {}
    for c in cont:
        by_date.setdefault(man.loc[c, "x_date"], []).append(c)

    org_f, trk_f, drv_f, whs_f, pln_f = first("ORG"), first("TRK"), first("DRV"), first("WHS"), first("PLN")
    lead = w.persons.set_index("person_id").loc[s.cast["SHIFTLEAD"]].first_name

    # family members of the organiser for the ordinary chats
    hh = w.persons[w.persons.address_id == persons.loc[s.cast["ORG"]].address_id]
    partner = hh[hh.person_id != s.cast["ORG"]]
    partner_name = partner.first_name.iloc[0] if len(partner) else "Sanne"
    partner_num = main.get(partner.person_id.iloc[0]) if len(partner) else "+31600000000"

    # ---------------------------------------------------------------- device 1: organiser (Kwik, text)
    d1_org_t = Chat("k1", "Bolle", [("Bolle", num("TRK"))])
    d1_org_d = Chat("k2", f"{drv_f} haven", [(f"{drv_f} haven", num("DRV"))])
    d1_org_w = Chat("k3", f"W {whs_f[0]}.", [(f"W {whs_f[0]}.", num("WHS"))])
    d1_fam = Chat("k4", "Schat ❤️", [("Schat ❤️", partner_num)])
    d1_tante = Chat("k5", "Tante", [("Tante", s.unknown_prepaid)])
    d1_voetbal = Chat("k6", "Zaterdag voetbal ⚽", [("Bolle", num("TRK"))] + [(n, None) for n in ("Mo", "Kees", "Jelle", "Rick")])
    ME = "Ik"

    # ---------------------------------------------------------------- device 2: trucker (Relay, JSON)
    d2_baas = Chat(101, "Baas", [("Baas", p3)])   # the organiser's number at the time the chat started
    d2_ma = Chat(102, "Ma", [("Ma", None)])
    d2_maten = Chat(103, "Maten", [("Dennis", None), ("Bilal", None), ("Org", None)])
    d2_verhuur = Chat(104, "Rietland Verhuur", [("Rietland Verhuur", "+31600217700")])

    # ---------------------------------------------------------------- device 3: driver (Kwik, text, clock in UTC)
    d3_org = Chat("k1", org_f, [(org_f, p3)])
    d3_partner = Chat("k2", "Liefje", [("Liefje", None)])
    d3_werk = Chat("k3", "VCT ploeg " + str(w.workers.set_index("person_id").loc[s.cast["DRV"]].team), [(lead, None), ("Ahmed", None), ("Piet", None), ("Kim", None)])

    # ---------------------------------------------------------------- device 4: warehouse worker (Relay, JSON)
    d4_org = Chat(201, "R", [("R", p3)])
    d4_werk = Chat(202, "W2 reach trucks", [("Sanne", None), ("Tom", None), ("Lukas", None)])
    d4_vriendin = Chat(203, "Mila", [("Mila", None)])

    # ordinary chatter
    _chatter(rng, d1_fam, [ME, "Schat ❤️"], START, END, 3.0, ["family", "food", "misc"])
    _chatter(rng, d1_voetbal, ["Bolle", "Mo", "Kees", ME, "Jelle", "Rick"], START, END, 1.2, ["football", "misc"])
    _chatter(rng, d1_org_t, [ME, "Bolle"], START, END, 0.5, ["football", "misc", "food"])
    _chatter(rng, d2_ma, ["Ma", "Ik"], START, END, 1.0, ["family", "food"])
    _chatter(rng, d2_maten, ["Dennis", "Bilal", "Ik", "Org"], START, END, 2.0, ["football", "misc", "food"])
    _chatter(rng, d3_partner, ["Liefje", "Ik"], START, END, 3.0, ["family", "food", "misc"])
    _chatter(rng, d3_werk, [lead, "Ahmed", "Ik", "Piet", "Kim"], START, END, 1.5, ["work", "misc"])
    _chatter(rng, d4_werk, ["Sanne", "Tom", "Ik", "Lukas"], START, END, 1.5, ["work", "misc"])
    _chatter(rng, d4_vriendin, ["Mila", "Ik"], START, END, 2.5, ["family", "food", "misc"])

    # ---------------------------------------------------------------- storyline
    def T(d, h, m, sec=None):
        return datetime.combine(d, time(h, m, int(rng.integers(0, 60)) if sec is None else sec))

    ops = {o["date"]: o for o in s.ops if o["kind"] == "rip"}
    for d in [x for x in SHIPMENT_DATES if START <= x < END]:
        o = ops[d]
        boxes = by_date[d]
        box = boxes[0]
        spaced = f"{box[:4]} {box[4:10]} {box[10]}"
        n1 = d + timedelta(days=1)
        # three days before: the supplier gives the green light
        d1_tante.say(T(d - timedelta(days=3), 21, 14), "Tante", "groen licht. 1 stuk, misschien 2")
        d1_tante.say(T(d - timedelta(days=3), 21, 31), ME, "👍 papieren?")
        written = [spaced, box.lower(), f"{box[:4]}-{box[4:]}"][SHIPMENT_DATES.index(d) % 3]
        d1_tante.say(T(d - timedelta(days=2), 9, 2), "Tante", written)
        if len(boxes) > 1:
            d1_tante.say(T(d - timedelta(days=2), 9, 4), "Tante", f"en {boxes[1][-5:]}")
        d1_tante.say(T(d - timedelta(days=2), 9, 10), ME, "ok ontvangen")
        # organiser tells the trucker to arrange the van
        msg = str(rng.choice(["donderdag weer fruit 🍌 regel jij de bus?", "do weer bananen. bus regelen", "donderdag fruitdag, bus nodig"]))
        d1_org_t.say(T(d - timedelta(days=2), 19, 40), ME, msg)
        d1_org_t.say(T(d - timedelta(days=2), 19, 52), "Bolle", "komt goed, haal hem do middag")
        d2_baas.say(T(d - timedelta(days=2), 19, 40), "Baas", msg)
        d2_baas.say(T(d - timedelta(days=2), 19, 52), "Ik", "komt goed, haal hem do middag")
        d2_verhuur.say(T(d - timedelta(days=1), 11, 3), "Rietland Verhuur",
                       f"Bevestiging reservering bestelbus, ophalen {d:%d-%m} 16:00, filiaal Veldhaven Centrum. Rijbewijs meenemen.")
        # the driver
        d1_org_d.say(T(d - timedelta(days=1), 20, 5), ME, "morgen nacht kan jij?")
        d1_org_d.say(T(d - timedelta(days=1), 20, 30), f"{drv_f} haven", f"moet ruilen, regel ik morgen met {lead}")
        d3_org.say(T(d - timedelta(days=1), 20, 5), org_f, "morgen nacht kan jij?")
        d3_org.say(T(d - timedelta(days=1), 20, 30), "Ik", f"moet ruilen, regel ik morgen met {lead}")
        d3_werk.say(T(d, 12, 48), "Ik", f"{lead} kan ik vannacht de nacht doen ipv laat? persoonlijk")
        d3_werk.say(T(d, 13, 21), lead, "is goed, pas ik aan")
        d1_org_d.say(T(d, 13, 40), f"{drv_f} haven", "geregeld. nacht")
        d3_org.say(T(d, 13, 40), "Ik", "geregeld. nacht")
        d1_org_d.say(T(d, 16, 2), ME, "P heeft hem in de 7 gezet, achterste rij")
        d3_org.say(T(d, 16, 2), org_f, "P heeft hem in de 7 gezet, achterste rij")
        # the night
        st, en = o["start"], o["end"]
        d1_org_t.say(st - timedelta(minutes=50), ME, "ben onderweg")
        d2_baas.say(st - timedelta(minutes=50), "Baas", "ben onderweg")
        d1_org_d.say(st - timedelta(minutes=3), ME, "we staan er")
        d3_org.say(st - timedelta(minutes=3), org_f, "we staan er")
        d1_org_d.say(st - timedelta(minutes=1), f"{drv_f} haven", "5 min")
        d3_org.say(st - timedelta(minutes=1), "Ik", "5 min")
        d1_org_d.say(en - timedelta(minutes=2), f"{drv_f} haven", "klaar. weg nu")
        d3_org.say(en - timedelta(minutes=2), "Ik", "klaar. weg nu")
        d1_org_d.say(en + timedelta(minutes=30), ME, "", "deleted")
        d3_org.say(en + timedelta(minutes=30), org_f, "ff wissen dit allemaal")
        d1_tante.say(en + timedelta(minutes=45), ME, "binnen 🍌")
        # the warehouse
        d1_org_w.say(T(n1, 9, 15), ME, "vanavond 2 pallets apart zetten. H19")
        d4_org.say(T(n1, 9, 15), "R", "vanavond 2 pallets apart zetten. H19")
        d1_org_w.say(T(n1, 15, 48), f"W {whs_f[0]}.", "ok nachtdienst gefixt")
        d4_org.say(T(n1, 15, 48), "Ik", "ok nachtdienst gefixt")
        d4_werk.say(T(n1, 15, 30), "Ik", "iemand zin om vannacht te ruilen? ik wil wel nacht")
        # money
        amount = str(rng.choice(["15k", "15", "vijftien", "15.000"]))
        d1_org_t.say(T(n1 + timedelta(days=1), 11, 20), ME, f"koffie ligt klaar, {amount}. op kantoor")
        d2_baas.say(T(n1 + timedelta(days=1), 11, 20), "Baas", f"koffie ligt klaar, {amount}. op kantoor")
        d1_org_t.say(T(n1 + timedelta(days=1), 11, 26), "Bolle", "niet alles tegelijk storten toch?")
        d2_baas.say(T(n1 + timedelta(days=1), 11, 26), "Ik", "niet alles tegelijk storten toch?")
        d1_org_t.say(T(n1 + timedelta(days=1), 11, 29), ME, "nee max 9800 per keer, verschillende dagen")
        d2_baas.say(T(n1 + timedelta(days=1), 11, 29), "Baas", "nee max 9800 per keer, verschillende dagen")
        d1_org_d.say(T(n1 + timedelta(days=4), 10, 2), ME, "2,5 komt via de zaak. omschrijving voorschot")
        d3_org.say(T(n1 + timedelta(days=4), 10, 2), org_f, "2,5 komt via de zaak. omschrijving voorschot")

    # the phone swap: the organiser sends his new number on 12 May
    swap = datetime(2026, 5, 12, 10, 41, 7)
    for chat, who in ((d2_baas, "Baas"), (d3_org, org_f), (d4_org, "R")):
        chat.say(swap, who, f"nieuw nr {p4[3:6]} {p4[6:9]} {p4[9:]} oude weggooien", fwd=(chat is d4_org))
    d1_org_t.say(swap, ME, f"nieuw nr {p4[3:6]} {p4[6:9]} {p4[9:]} oude weggooien")
    # the trucker visits the storage unit and talks about it in a code
    for d in daterange(START, END):
        if d.weekday() == 1 and rng.random() < 0.5:
            d2_maten.say(T(d, 18, 50), "Ik", str(rng.choice(["ben ff naar kantoor, kom later", "eerst nog ff kantoor", "na kantoor kom ik"])))
    # an English conversation from the trucker with a cousin abroad, partly about nothing
    d2_cousin = Chat(105, "Neef", [("Neef", "+3160" + "9911123")])
    for d in daterange(START, END):
        if rng.random() < 0.12:
            t = T(d, int(rng.integers(12, 23)), int(rng.integers(0, 59)))
            for body in rng.choice(["how are you bro", "all good here", "weather is crazy", "send pics of the baby",
                                    "when you come over?", "busy busy", "miss you man", "haha true"], 2, replace=False):
                d2_cousin.say(t, str(rng.choice(["Neef", "Ik"])), str(body))
                t += timedelta(minutes=float(rng.uniform(1, 30)))

    # a few messages over several lines (shopping lists), which break naive line-by-line parsing
    lists = ["boodschappen:\nmelk\nbrood\npindakaas", "nog halen:\n- luiers\n- appels\n- koffie",
             "lijstje voor zaterdag\nchips\ncola\nbier 2 kratten", "vergeet niet:\ntandarts 14:30\npakketje ophalen"]
    for i, chat, who in ((0, d1_fam, "Schat ❤️"), (1, d1_fam, ME), (2, d1_fam, "Schat ❤️"),
                         (1, d3_partner, "Liefje"), (3, d3_partner, "Liefje"), (0, d3_partner, "Ik")):
        day = START + timedelta(days=int(rng.integers(0, (END - START).days)))
        chat.say(datetime.combine(day, time(int(rng.integers(9, 20)), int(rng.integers(0, 59)), int(rng.integers(0, 60)))), who, lists[i])

    devices = {
        "device_01_kwik.txt": ("kwik", [d1_org_t, d1_org_d, d1_org_w, d1_fam, d1_tante, d1_voetbal], 0),
        "device_02_relay.json": ("relay", [d2_baas, d2_ma, d2_maten, d2_verhuur, d2_cousin], 0),
        "device_03_kwik.txt": ("kwik", [d3_org, d3_partner, d3_werk], 1),   # clock in UTC
        "device_04_relay.json": ("relay", [d4_org, d4_werk, d4_vriendin], 0),
    }
    owner_numbers = {"device_01_kwik.txt": p4, "device_02_relay.json": num("TRK"),
                     "device_03_kwik.txt": num("DRV"), "device_04_relay.json": num("WHS")}
    files = {}
    contacts = []
    for fname, (fmt, chats, utc_clock) in devices.items():
        for c in chats:
            for name, n in c.members:
                if n:
                    contacts.append(dict(device=fname.split("_")[0] + "_" + fname.split("_")[1], contact_name=name, number=n))
        if fmt == "kwik":
            files[fname] = _kwik(chats, utc_clock)
        else:
            files[fname] = _relay(rng, chats, owner_numbers[fname])
    s.truth["devices"] = {k: owner_numbers[k] for k in devices}
    contacts = pd.DataFrame(contacts).drop_duplicates().reset_index(drop=True)
    return files, contacts


def _kwik(chats, utc_clock):
    out = []
    for c in chats:
        out.append(f"===== Chat: {c.title} =====")
        for t, who, body, kind, fwd in sorted(c.msgs, key=lambda m: m[0]):
            if not (START <= t.date() <= END):
                continue
            tt = local_to_utc(t) if utc_clock else t
            if kind == "deleted":
                body = "Dit bericht is verwijderd"
            elif kind == "image":
                body = "<Media weggelaten>"
            prefix = "[Doorgestuurd] " if fwd else ""
            out.append(f"[{tt:%d-%m-%Y, %H:%M:%S}] {who}: {prefix}{body}")
        out.append("")
    return "\n".join(out)


def _relay(rng, chats, owner):
    js = {"export": {"app": "Relay", "version": "4.12.1", "owner": owner, "exported_at": "2026-06-03T09:12:44Z"},
          "chats": [], "messages": []}
    mid = 1
    for c in chats:
        js["chats"].append({"chat_id": c.chat_id, "title": c.title,
                            "participants": [{"name": n, "number": num} for n, num in c.members]})
        for t, who, body, kind, fwd in sorted(c.msgs, key=lambda m: m[0]):
            if not (START <= t.date() <= END):
                continue
            ms = int((local_to_utc(t) - datetime(1970, 1, 1)).total_seconds() * 1000)
            msg = {"id": mid, "chat_id": c.chat_id, "sender": "owner" if who == "Ik" else who,
                   "timestamp_ms": ms, "type": kind, "body": None if kind == "deleted" else body}
            if fwd:
                msg["forwarded"] = True
            js["messages"].append(msg)
            mid += 1
    return json.dumps(js, ensure_ascii=False, indent=1)
