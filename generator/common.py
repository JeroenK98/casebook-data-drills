"""Shared building blocks: randomness, geography, road network, identifiers, names, time."""
from __future__ import annotations

import math
import string
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import networkx as nx
import numpy as np

SEED = 20260101
TZ = ZoneInfo("Europe/Amsterdam")
UTC = ZoneInfo("UTC")

PERIOD_START = datetime(2026, 1, 1)
PERIOD_END = datetime(2026, 7, 1)  # exclusive


def rng_for(name: str, seed: int = SEED) -> np.random.Generator:
    """A separate, reproducible random stream per module, so editing one module
    does not change the output of the others."""
    h = sum((i + 1) * ord(c) for i, c in enumerate(name))
    return np.random.default_rng([seed, h])


# --------------------------------------------------------------------------- geography
# Veldhaven lies in a box in the North Sea: 52.00-52.30 N, 3.00-3.60 E.

@dataclass
class Zone:
    name: str
    kind: str  # port, residential, industrial, logistics, rural
    lat0: float
    lat1: float
    lon0: float
    lon1: float

    def sample(self, rng, n=1):
        lat = rng.uniform(self.lat0, self.lat1, n)
        lon = rng.uniform(self.lon0, self.lon1, n)
        return lat, lon

    @property
    def centre(self):
        return ((self.lat0 + self.lat1) / 2, (self.lon0 + self.lon1) / 2)

    def contains(self, lat, lon):
        return (self.lat0 <= lat <= self.lat1) and (self.lon0 <= lon <= self.lon1)


ZONES = {
    "VCT": Zone("Veldhaven Container Terminal", "port", 52.150, 52.190, 3.040, 3.100),
    "FRUIT": Zone("Fruitkade reefer terminal", "port", 52.120, 52.145, 3.050, 3.090),
    "DISTRI": Zone("Distripark West", "logistics", 52.100, 52.120, 3.110, 3.160),
    "SLIKKEN": Zone("De Slikken industrial estate", "industrial", 52.198, 52.222, 3.140, 3.190),
    "CENTRE": Zone("Veldhaven centre", "residential", 52.128, 52.152, 3.280, 3.320),
    "NORTH": Zone("Veldhaven Noord", "residential", 52.155, 52.185, 3.265, 3.335),
    "SOUTH": Zone("Veldhaven Zuid", "residential", 52.095, 52.125, 3.265, 3.335),
    "WEST": Zone("Veldhaven West", "residential", 52.125, 52.160, 3.230, 3.270),
    "OOSTMEER": Zone("Oostmeer", "residential", 52.228, 52.252, 3.460, 3.505),
    "KREEK": Zone("Kreek", "residential", 52.038, 52.062, 3.430, 3.475),
    "HAVENHUIS": Zone("Havenhuis business centre", "office", 52.146, 52.149, 3.248, 3.252),
}

# warehouses inside Distripark West
WAREHOUSES = {
    "W1": (52.106, 3.118),
    "W2": (52.110, 3.135),
    "W3": (52.114, 3.150),
}

R_EARTH_KM = 6371.0088


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * R_EARTH_KM * np.arcsin(np.sqrt(a))


def bearing_deg(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    y = np.sin(lon2 - lon1) * np.cos(lat2)
    x = np.cos(lat1) * np.sin(lat2) - np.sin(lat1) * np.cos(lat2) * np.cos(lon2 - lon1)
    return (np.degrees(np.arctan2(y, x)) + 360) % 360


def jitter(rng, lat, lon, metres):
    dlat = rng.normal(0, metres / 111_000)
    dlon = rng.normal(0, metres / (111_000 * math.cos(math.radians(lat))))
    return lat + dlat, lon + dlon


# --------------------------------------------------------------------------- road network
NODES = {
    "G_VCT": (52.168, 3.102),      # gate of the container terminal
    "G_FRUIT": (52.134, 3.092),    # gate of the reefer terminal
    "G_DISTRI": (52.118, 3.163),   # entrance Distripark
    "G_SLIKKEN": (52.200, 3.170),  # entrance De Slikken
    "J_PORT": (52.150, 3.140),     # port junction
    "J_HAVEN": (52.146, 3.200),    # Havenweg midway
    "R_WEST": (52.140, 3.255),     # ring road west
    "R_NORTH": (52.172, 3.300),    # ring road north
    "R_EAST": (52.140, 3.345),     # ring road east
    "R_SOUTH": (52.108, 3.300),    # ring road south
    "CENTRE": (52.140, 3.300),
    "J_OOST": (52.200, 3.400),
    "OOSTMEER": (52.240, 3.480),
    "J_KREEK": (52.080, 3.385),
    "KREEK": (52.050, 3.450),
}

EDGES = [
    ("G_VCT", "J_PORT", "Terminalweg", 60),
    ("G_FRUIT", "J_PORT", "Fruitkade", 50),
    ("G_DISTRI", "J_PORT", "Distriweg", 50),
    ("G_SLIKKEN", "J_PORT", "Slikkenweg", 60),
    ("J_PORT", "J_HAVEN", "Havenweg", 80),
    ("J_HAVEN", "R_WEST", "Havenweg", 80),
    ("R_WEST", "R_NORTH", "Ring", 70),
    ("R_NORTH", "R_EAST", "Ring", 70),
    ("R_EAST", "R_SOUTH", "Ring", 70),
    ("R_SOUTH", "R_WEST", "Ring", 70),
    ("R_WEST", "CENTRE", "Westsingel", 40),
    ("R_NORTH", "CENTRE", "Noordsingel", 40),
    ("R_EAST", "CENTRE", "Oostsingel", 40),
    ("R_SOUTH", "CENTRE", "Zuidsingel", 40),
    ("R_NORTH", "J_OOST", "Oostmeerseweg", 80),
    ("R_EAST", "J_OOST", "Polderweg", 60),
    ("J_OOST", "OOSTMEER", "Oostmeerseweg", 80),
    ("R_SOUTH", "J_KREEK", "Kreekweg", 80),
    ("R_EAST", "J_KREEK", "Dijkweg", 60),
    ("J_KREEK", "KREEK", "Kreekweg", 80),
    ("G_SLIKKEN", "R_NORTH", "Noorderhavenweg", 70),
]

# Cameras: (camera_id, edge from, edge to, fraction along edge, name)
CAMERAS = [
    ("CAM01", "G_VCT", "J_PORT", 0.05, "Terminalweg gate VCT"),
    ("CAM02", "G_VCT", "J_PORT", 0.60, "Terminalweg viaduct"),
    ("CAM03", "G_FRUIT", "J_PORT", 0.05, "Fruitkade gate"),
    ("CAM04", "G_DISTRI", "J_PORT", 0.10, "Distriweg entrance"),
    ("CAM05", "G_SLIKKEN", "J_PORT", 0.10, "Slikkenweg south"),
    ("CAM06", "J_PORT", "J_HAVEN", 0.20, "Havenweg km 2"),
    ("CAM07", "J_PORT", "J_HAVEN", 0.75, "Havenweg km 5"),
    ("CAM08", "J_HAVEN", "R_WEST", 0.50, "Havenweg km 8"),
    ("CAM09", "R_WEST", "R_NORTH", 0.30, "Ring north-west"),
    ("CAM10", "R_WEST", "R_NORTH", 0.80, "Ring Noordpoort"),
    ("CAM11", "R_NORTH", "R_EAST", 0.40, "Ring north-east"),
    ("CAM12", "R_EAST", "R_SOUTH", 0.30, "Ring Oostpoort"),
    ("CAM13", "R_EAST", "R_SOUTH", 0.75, "Ring south-east"),
    ("CAM14", "R_SOUTH", "R_WEST", 0.40, "Ring Zuidpoort"),
    ("CAM15", "R_SOUTH", "R_WEST", 0.85, "Ring south-west"),
    ("CAM16", "R_WEST", "CENTRE", 0.50, "Westsingel"),
    ("CAM17", "R_NORTH", "CENTRE", 0.50, "Noordsingel"),
    ("CAM18", "R_EAST", "CENTRE", 0.50, "Oostsingel"),
    ("CAM19", "R_SOUTH", "CENTRE", 0.50, "Zuidsingel"),
    ("CAM20", "R_NORTH", "J_OOST", 0.30, "Oostmeerseweg west"),
    ("CAM21", "J_OOST", "OOSTMEER", 0.50, "Oostmeerseweg east"),
    ("CAM22", "J_OOST", "OOSTMEER", 0.95, "Oostmeer entrance"),
    ("CAM23", "R_EAST", "J_OOST", 0.50, "Polderweg"),
    ("CAM24", "R_SOUTH", "J_KREEK", 0.40, "Kreekweg north"),
    ("CAM25", "J_KREEK", "KREEK", 0.50, "Kreekweg south"),
    ("CAM26", "J_KREEK", "KREEK", 0.95, "Kreek entrance"),
    ("CAM27", "R_EAST", "J_KREEK", 0.50, "Dijkweg"),
    ("CAM28", "G_SLIKKEN", "R_NORTH", 0.30, "Noorderhavenweg west"),
    ("CAM29", "G_SLIKKEN", "R_NORTH", 0.75, "Noorderhavenweg east"),
    ("CAM30", "J_HAVEN", "R_WEST", 0.10, "Havenweg km 6"),
    ("CAM31", "R_NORTH", "R_EAST", 0.85, "Ring Oostmeer junction"),
    ("CAM32", "R_WEST", "R_NORTH", 0.05, "Ring west junction"),
    ("CAM33", "G_DISTRI", "J_PORT", 0.70, "Distriweg north"),
    ("CAM34", "G_FRUIT", "J_PORT", 0.70, "Fruitkade north"),
    ("CAM35", "G_SLIKKEN", "J_PORT", 0.80, "Slikkenweg north"),
]

NODE_ZONE = {  # which road node serves which zone
    "VCT": "G_VCT", "FRUIT": "G_FRUIT", "DISTRI": "G_DISTRI", "SLIKKEN": "G_SLIKKEN",
    "CENTRE": "CENTRE", "NORTH": "R_NORTH", "SOUTH": "R_SOUTH", "WEST": "R_WEST",
    "OOSTMEER": "OOSTMEER", "KREEK": "KREEK", "HAVENHUIS": "R_WEST",
}


def build_road_graph():
    g = nx.Graph()
    for n, (lat, lon) in NODES.items():
        g.add_node(n, lat=lat, lon=lon)
    for a, b, road, speed in EDGES:
        km = float(haversine_km(*NODES[a], *NODES[b])) * 1.25  # roads are not straight
        g.add_edge(a, b, road=road, speed=speed, km=km, minutes=km / speed * 60)
    return g


ROADS = build_road_graph()


def camera_positions():
    out = {}
    for cid, a, b, f, name in CAMERAS:
        la = NODES[a][0] + f * (NODES[b][0] - NODES[a][0])
        lo = NODES[a][1] + f * (NODES[b][1] - NODES[a][1])
        out[cid] = (round(la, 5), round(lo, 5), a, b, f, name)
    return out


CAMERA_POS = camera_positions()


from functools import lru_cache


@lru_cache(maxsize=None)
def route(a: str, b: str):
    """Shortest route between two road nodes as a list of nodes."""
    if a == b:
        return (a,)
    return tuple(nx.shortest_path(ROADS, a, b, weight="minutes"))


# --------------------------------------------------------------------------- identifiers
def luhn_digit(num: str) -> str:
    total = 0
    for i, d in enumerate(reversed(num)):
        n = int(d)
        if i % 2 == 0:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return str((10 - total % 10) % 10)


def make_imei(rng, tac: str) -> str:
    body = tac + "".join(rng.choice(list("0123456789"), 6))
    return body + luhn_digit(body)


# Fictional type allocation codes (8 digits), one per invented handset model
HANDSET_MODELS = {
    "99001234": ("Lumo", "L5"),
    "99001250": ("Lumo", "L7 Pro"),
    "99011870": ("Vexa", "V12"),
    "99011902": ("Vexa", "V14 Lite"),
    "99020455": ("Orra", "One"),
    "99033001": ("Tikko", "T3 basic"),   # cheap feature phone, typical for prepaid use
    "99033017": ("Tikko", "T4 flip"),
}

ISO6346_VALUES = {}
_v = 10
for _c in string.ascii_uppercase:
    if _v % 11 == 0:
        _v += 1
    ISO6346_VALUES[_c] = _v
    _v += 1


def iso6346_check(code10: str) -> str:
    total = 0
    for i, c in enumerate(code10):
        val = ISO6346_VALUES[c] if c.isalpha() else int(c)
        total += val * (2 ** i)
    return str(total % 11 % 10)


# Invented owner codes (the U is the category identifier for freight containers)
CONTAINER_OWNERS = ["QVLU", "XKRU", "ZPTU", "JQHU", "WXEU", "VQNU", "KZRU", "QBSU"]


def make_container(rng, owner=None) -> str:
    owner = owner or rng.choice(CONTAINER_OWNERS)
    serial = "".join(rng.choice(list("0123456789"), 6))
    return owner + serial + iso6346_check(owner + serial)


def make_plate(rng) -> str:
    """Dutch-looking side codes that can never be real: always a vowel or a Q."""
    cons = list("BDFGHJKLNPRSTVXZ")
    special = list("AEIOUQ")
    letters = lambda k: [str(rng.choice(cons)) for _ in range(k)]
    digits = lambda k: "".join(rng.choice(list("0123456789"), k))
    pattern = rng.integers(0, 4)
    if pattern == 0:  # XX-999-X
        l = letters(3)
        l[rng.integers(0, 3)] = str(rng.choice(special))
        return f"{l[0]}{l[1]}-{digits(3)}-{l[2]}"
    if pattern == 1:  # 99-XXX-9
        l = letters(3)
        l[rng.integers(0, 3)] = str(rng.choice(special))
        return f"{digits(2)}-{''.join(l)}-{digits(1)}"
    if pattern == 2:  # X-999-XX
        l = letters(3)
        l[rng.integers(0, 3)] = str(rng.choice(special))
        return f"{l[0]}-{digits(3)}-{l[1]}{l[2]}"
    l = letters(2)  # XX-99-XX style is not used for new cars, but 9-XXX-99 is
    l2 = letters(1)
    l[rng.integers(0, 2)] = str(rng.choice(special))
    return f"{digits(1)}-{l[0]}{l[1]}{l2[0]}-{digits(2)}"


def make_msisdn(rng) -> str:
    """Fictional mobile numbers in E.164: +31 6 0 followed by seven digits."""
    return "+3160" + "".join(rng.choice(list("0123456789"), 7))


def make_iban(rng, bank: str) -> str:
    """Dutch-shaped IBAN with an invented bank code and a correct check number."""
    acct = "".join(rng.choice(list("0123456789"), 10))
    bban = bank + acct
    numeric = "".join(str(int(c, 36)) for c in bban + "NL00")
    check = 98 - int(numeric) % 97
    return f"NL{check:02d}{bban}"


BANK_CODES = {"A": "VELD", "B": "KUST"}  # Veldhavense Bank, Kustbank (fictional)


def make_foreign_iban(rng, country="EC") -> str:
    # deliberately not valid in any real format; used for overseas trading partners
    return country + "".join(rng.choice(list("0123456789"), 2)) + "XB" + "".join(rng.choice(list("0123456789"), 14))


# --------------------------------------------------------------------------- names
FIRST_NAMES_M = [
    "Daan", "Sem", "Lucas", "Milan", "Levi", "Bram", "Thijs", "Jesse", "Ruben", "Niels", "Kevin", "Dennis",
    "Mark", "Peter", "Jan", "Kees", "Henk", "Wim", "Gerrit", "Rob", "Sander", "Bas", "Tim", "Joost",
    "Mohamed", "Youssef", "Ayoub", "Bilal", "Hamza", "Karim", "Mehmet", "Emre", "Burak", "Kerem",
    "Ricardo", "Romano", "Dwayne", "Jerrel", "Glenn", "Marcel", "Piotr", "Tomasz", "Kamil", "Marek",
    "Stefan", "Rik", "Vincent", "Erik", "Jeroen", "Martijn", "Arjen", "Hugo", "Luuk", "Finn",
]
FIRST_NAMES_F = [
    "Emma", "Julia", "Sophie", "Lotte", "Anna", "Fleur", "Sanne", "Lisa", "Eva", "Iris", "Noor", "Femke",
    "Marieke", "Ingrid", "Petra", "Monique", "Anja", "Linda", "Esther", "Karin", "Yvonne", "Marloes",
    "Fatima", "Samira", "Naima", "Imane", "Zeynep", "Elif", "Ayse", "Merve", "Shanice", "Kimberley",
    "Priscilla", "Joyce", "Agnieszka", "Katarzyna", "Magda", "Ewa", "Nina", "Roos", "Mila", "Tess",
]
LAST_NAMES = [
    "de Jong", "Jansen", "de Vries", "van den Berg", "van Dijk", "Bakker", "Janssen", "Visser", "Smit",
    "Meijer", "de Boer", "Mulder", "de Groot", "Bos", "Vos", "Peters", "Hendriks", "van Leeuwen", "Dekker",
    "Brouwer", "de Wit", "Dijkstra", "Smits", "de Graaf", "van der Meer", "van der Linden", "Kok", "Jacobs",
    "de Haan", "Vermeulen", "van den Heuvel", "van der Veen", "van den Broek", "de Bruijn", "de Bruin",
    "van der Heijden", "Schouten", "van Beek", "Willems", "van Vliet", "Hoekstra", "Maas", "Verhoeven",
    "Koster", "van Dam", "Prins", "Blom", "Huisman", "Peeters", "Kuipers", "van Wijk", "Post",
    "El Amrani", "Bouzid", "Benali", "El Idrissi", "Ouali", "Haddou", "Aksoy", "Yilmaz", "Kaya", "Demir",
    "Celik", "Sahin", "Doornbos", "Pinas", "Kross", "Wijngaarde", "Lieuw", "Nowak", "Kowalski",
    "Wisniewski", "Zielinski", "Lewandowski", "Brink", "Kramer", "Zwart", "Hofman", "Timmermans",
]

STREET_PARTS_A = [
    "Molen", "Kade", "Dijk", "Haven", "Zee", "Polder", "Kerk", "Linden", "Eiken", "Wilgen", "Beuken",
    "Vissers", "Loods", "Sluis", "Duin", "Kreek", "Meeuwen", "Anker", "Schelp", "Zand", "Riet", "Wind",
    "Zuider", "Noorder", "Ooster", "Wester", "Tij", "Boei", "Kompas", "Getijde", "Stuurman", "Kapitein",
]
STREET_PARTS_B = ["straat", "weg", "laan", "kade", "plein", "singel", "hof", "pad", "dreef"]

COMPANY_WORDS = [
    "Kreekhof", "Havenzicht", "Noordkust", "Delta", "Polderland", "Zeewind", "Ankerpunt", "Getij",
    "Duinrand", "Veldkade", "Westwal", "Meeuwhoek", "Slikkenburg", "Baken", "Kompas", "Boeiput",
    "Tijlijn", "Stuurboord", "Bakboord", "Rietland", "Oostvaart", "Lichtschip", "Kustlijn", "Zandplaat",
]
COMPANY_TRADES = [
    ("Fresh Trading", "4631"), ("Import & Export", "4690"), ("Logistics", "5229"), ("Transport", "4941"),
    ("Holding", "6420"), ("Vastgoed", "6820"), ("Bouw", "4120"), ("Installatietechniek", "4322"),
    ("Food Service", "5629"), ("Cafetaria", "5610"), ("Autobedrijf", "4511"), ("Schoonmaak", "8121"),
    ("Beveiliging", "8010"), ("Consultancy", "7022"), ("Verhuur", "7711"), ("Visgroothandel", "4638"),
    ("Groenten en Fruit", "4631"), ("Koeltransport", "4941"), ("Expeditie", "5229"), ("Administratie", "6920"),
]
LEGAL_FORMS = ["B.V.", "B.V.", "B.V.", "V.O.F.", "Eenmanszaak", "Holding B.V."]


# --------------------------------------------------------------------------- time helpers
def daterange(start: date, end: date):
    d = start
    while d < end:
        yield d
        d += timedelta(days=1)


def local_to_utc(dt_naive_local: datetime) -> datetime:
    """Interpret a naive local wall-clock time in Europe/Amsterdam and return naive UTC."""
    aware = dt_naive_local.replace(tzinfo=TZ)
    return aware.astimezone(UTC).replace(tzinfo=None)


def utc_to_local(dt_naive_utc: datetime) -> datetime:
    return dt_naive_utc.replace(tzinfo=UTC).astimezone(TZ).replace(tzinfo=None)
