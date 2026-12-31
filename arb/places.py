"""Where a headline happened.

The names come from the map itself, its mines, plants, ports and countries, plus the straits and the seas. The most precise
name wins. A headline that names two countries and gives no clue is left without a place, since a wrong mark is worse than
none.
"""

import json
import re
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).parent.parent / "web" / "data"

WATERS = {                 # what the press writes: (name, lon, lat)
    r"strait of hormuz|hormuz": ("Strait of Hormuz", 56.4, 26.5),
    r"persian gulf|gulf shipping|across the gulf": ("Persian Gulf", 51.5, 27.0),
    r"gulf of oman": ("Gulf of Oman", 58.5, 24.8),
    r"bab[- ]el[- ]mandeb": ("Bab el-Mandeb", 43.3, 12.6),
    r"red sea": ("Red Sea", 38.5, 20.5),
    r"gulf of aden": ("Gulf of Aden", 47.5, 12.3),
    r"suez canal|suez": ("Suez Canal", 32.5, 30.4),
    r"panama canal": ("Panama Canal", -79.7, 9.1),
    r"black sea": ("Black Sea", 35.0, 43.8),
    r"baltic (?:sea|ports?)": ("Baltic Sea", 19.5, 57.5),
    r"north sea": ("North Sea", 2.5, 57.5),
    r"caribbean": ("Caribbean Sea", -72.0, 15.0),
    r"gulf of guinea": ("Gulf of Guinea", 3.0, 3.0),
    r"basrah?": ("Basra", 48.8, 29.7),
    r"kharg": ("Kharg Island", 50.3, 29.2),
    r"sea of azov": ("Sea of Azov", 36.6, 46.0),
    r"rhine": ("Rhine at Kaub", 7.76, 50.09),
    r"singapore strait|strait of malacca|malacca": ("Strait of Malacca", 100.4, 3.6),
    r"florida straits?": ("Florida Straits", -81.0, 24.2),
    r"us gulf coast|gulf coast": ("US Gulf Coast", -93.5, 29.5),
    r"pilbara": ("Pilbara", 118.6, -21.5),
    r"queensland": ("Queensland", 148.5, -22.0),
    r"copperbelt": ("Copperbelt", 27.5, -12.0),
}
COUNTRIES = {              # what the press writes: code on the map
    "algeria": "DZ", "angola": "AO", "argentina": "AR", "australia": "AU", "azerbaijan": "AZ", "bahrain": "BH", "bolivia": "BO", "brazil": "BR", "canada": "CA", "chile": "CL",
    "china": "CN", "colombia": "CO", "dr congo": "CD", "drc": "CD", "congo": "CD", "cuba": "CU", "egypt": "EG", "finland": "FI", "gabon": "GA", "germany": "DE", "ghana": "GH", "guinea": "GN",
    "guyana": "GY", "india": "IN", "indonesia": "ID", "iran": "IR", "iraq": "IQ", "ivory coast": "CI", "japan": "JP", "kazakhstan": "KZ", "kuwait": "KW", "libya": "LY", "madagascar": "MG",
    "malaysia": "MY", "mexico": "MX", "mongolia": "MN", "mozambique": "MZ", "myanmar": "MM", "netherlands": "NL", "new caledonia": "NC", "nigeria": "NG", "norway": "NO", "oman": "OM", "pakistan": "PK",
    "papua new guinea": "PG", "peru": "PE", "philippines": "PH", "poland": "PL", "qatar": "QA", "russia": "RU", "saudi arabia": "SA", "south africa": "ZA", "south korea": "KR", "spain": "ES",
    "sweden": "SE", "taiwan": "TW", "thailand": "TH", "trinidad": "TT", "turkey": "TR", "türkiye": "TR", "uae": "AE", "ukraine": "UA", "united states": "US", "venezuela": "VE", "vietnam": "VN",
    "yemen": "YE", "zambia": "ZM", "zimbabwe": "ZW",
}
ADJECTIVES = {"australian": "AU", "brazilian": "BR", "canadian": "CA", "chilean": "CL", "chinese": "CN", "colombian": "CO", "congolese": "CD", "guinean": "GN", "indian": "IN", "indonesian": "ID",
              "iranian": "IR", "iraqi": "IQ", "libyan": "LY", "mexican": "MX", "mongolian": "MN", "nigerian": "NG", "norwegian": "NO", "peruvian": "PE", "qatari": "QA", "russian": "RU", "saudi": "SA",
              "south african": "ZA", "turkish": "TR", "ukrainian": "UA", "venezuelan": "VE", "zambian": "ZM", "zimbabwean": "ZW"}
COMMON = set("""central pacific colorado mission victoria eagle century liberty spring pioneer premier triumph atlantic phoenix trident summit antelope robinson coastal energy delta norte corpus hope duke gibraltar
genesis georgia granite freedom independence arcelormittal freeport galaxy helena adaro hengli pluto troll trail tamar spence taylor portland richmond salvador sentinel resolution offshore others ecuador thames mobile
bluff toledo pipechina prelude renison hillside whiting bailey berri mariana marjan navan surat trombetas gunbuster huayue shenhuo weiqiao xinfa sakura""".split()) | {"new york", "ship to ship"}      # companies and names that also mean something else
PRODUCTION = re.compile(r"\b(plants?|mines?|mining|miners?|smelters?|refiner(?:y|ies)|mills?|furnaces?|oil ?fields?|gas ?fields?|output|production|facilit(?:y|ies)|trains?)\b")
LOGISTICS = re.compile(r"\b(tankers?|ships?|vessels?|carriers?|ports?|shipping|cargo(?:es)?|canal|strait|rail(?:way)?|pipeline|terminal|transits?|draft|barges?|trucks?|seafarers|crew)\b")
POLICY = re.compile(r"\b(bans?|banned|tariffs?|quotas?|sanctions?|blacklist(?:s|ed)?|export (?:duty|duties|tax|curbs?)|licen[cs]es?|embargo|moratorium|royalt(?:y|ies))\b")


@lru_cache(maxsize=1)
def names():
    """[(pattern, name, lon, lat, rank)]. A mine or a plant comes before a strait, a port and a country."""
    out = [(re.compile(rf"\b(?:{rx})\b"), n, x, y, 1) for rx, (n, x, y) in WATERS.items()]
    if not DATA.exists():
        return out
    read = lambda f: json.loads((DATA / f).read_text(encoding="utf-8"))
    seen = set(COMMON) | set(COUNTRIES) | set(ADJECTIVES)

    def add(name, x, y, rank):
        for n in re.split(r", | and |/", name if isinstance(name, str) else name[0]):
            low = n.lower().strip()
            if len(low) > 4 and low not in seen:
                seen.add(low)
                out.append((re.compile(rf"\b{re.escape(low)}\b"), n.strip(), x, y, rank))

    for rows in read("sites.json")["sites"].values():
        for s in rows:
            add(s["n"], s["x"], s["y"], 0)
    for p in read("reserves.json")["places"]:
        add(p["n"], p["x"], p["y"], 0)
    for chain in read("index.json") and sorted({r[0] for r in read("index.json")}):
        for r in read(f"{chain}.json")["routes"]:
            if not r.get("land"):
                for port in r["lp"] + r["dp"]:
                    if len(port) < 4 or not port[3]:       # a likely port is not a known one
                        add(port[0], port[1], port[2], 2)
    label = read("places.json")["c"]
    for group, rank in ((COUNTRIES, 3), (ADJECTIVES, 4)):
        for word, code in group.items():
            if code in label:
                name = next(k for k, v in COUNTRIES.items() if v == code)
                out.append((re.compile(rf"\b{re.escape(word)}(?:'s|s')?\b(?! (?:attacks?|strikes?)\b)"), {"uae": "UAE", "dr congo": "DR Congo"}.get(name, name.title()), label[code][0], label[code][1], rank))
    return sorted(out, key=lambda r: r[4])


def find(text):
    """The place of a headline in lower case, or None."""
    hits = [(rank, m.start(), n, x, y) for rx, n, x, y, rank in names() for m in [rx.search(text)] if m]
    if not hits:
        return None
    best = min(h[0] for h in hits)
    top = {h[2]: h for h in hits if h[0] == best}
    if len(top) > 1 and best >= 3:                         # two countries, so only a clear clue decides
        clue = [h for h in top.values() if re.search(r"\b(?:in|at|off|near|from|inside)(?: the)?(?: coast of)? $", text[:h[1]])]
        if len(clue) != 1:
            return None
        top = {clue[0][2]: clue[0]}
    rank, _, n, x, y = min(top.values(), key=lambda h: h[1])
    return dict(n=n, x=round(x, 2), y=round(y, 2), rank=rank)


def touches(text, spot):
    """p production, l logistics, d a decision of a government."""
    if spot["n"] in {w[0] for w in WATERS.values()} - {"Pilbara", "Queensland", "Copperbelt", "US Gulf Coast"}:
        return "l"
    return "p" if PRODUCTION.search(text) else "l" if LOGISTICS.search(text) else "d" if POLICY.search(text) else "p"
