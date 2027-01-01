"""Earthquakes, cyclones, floods, volcanoes and new leaders, read every night and set beside the places of the map.

USGS gives the earthquakes, GDACS the other alerts and Wikidata the heads of state and of government. All three are free
and open. Each text is made here in English and in French. What was read is kept in data/, so a feed that does not answer
leaves the page of the night before, and a leader only counts as new when a later night names somebody else.
"""

import json
import logging
import math
import re
import unicodedata
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests

log = logging.getLogger(__name__)

AGENT = "commodity-arb-monitor (+https://github.com/alanlegourrierec/commodity-arb-monitor)"
QUAKES = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_month.geojson"
ALERTS = "https://www.gdacs.org/xml/rss.xml"
PEOPLE = "https://query.wikidata.org/sparql"
ASK = """SELECT ?iso ?role ?p ?en ?fr ?start WHERE {
  hint:Query hint:optimizer "None" .
  ?c wdt:P297 ?iso .
  { ?c p:P6 ?s . ?s a wikibase:BestRank ; ps:P6 ?p . BIND("gov" AS ?role) } UNION { ?c p:P35 ?s . ?s a wikibase:BestRank ; ps:P35 ?p . BIND("state" AS ?role) }
  FILTER NOT EXISTS { ?s pq:P582 ?end }
  OPTIONAL { ?s pq:P580 ?start }
  OPTIONAL { ?p rdfs:label ?en . FILTER(LANG(?en) = "en") }
  OPTIONAL { ?p rdfs:label ?fr . FILTER(LANG(?fr) = "fr") }
}"""                        # the clauses run in this order, which takes two seconds. Left to itself the service needs more than a minute
DAYS = 30                  # an alert stays on the map for a month
MOST = 40                  # and only the strongest are kept
NEW = 400                  # days during which a change of leader is told
REACH = ((7.5, 500), (7, 350), (6.5, 230), (6, 150), (5.5, 90), (5, 50), (4.5, 15))      # from that magnitude, damage may reach that far in km
ROUND = {"TC": 250, "FL": 120, "VO": 60, "DR": 200, "WF": 40}
STORM = 118                # km/h, the wind of a cyclone of the first category
GD = {"gdacs": "http://www.gdacs.org", "geo": "http://www.w3.org/2003/01/geo/wgs84_pos#"}
TOKEN = {                  # the raw material of each stage of each map
    "oil": ("oil", "fuels", "fuels"), "gas": ("lng", "gas", "lpg"), "coal": ("coal", "coking"), "uranium": ("uranium",) * 3, "steel": ("iron", "coking", "steel", "scrap"), "alloys": ("manganese", "chrome", "ferroalloys"),
    "aluminium": ("bauxite", "alumina", "aluminium"), "copper": ("copper",) * 3, "zinc": ("zinc", "lead", "zinc", "lead"), "nickel": ("nickel",) * 4, "cobalt": ("cobalt",) * 3, "tin": ("tin",) * 2, "lithium": ("lithium",) * 3, "rare": ("rare",) * 3,
}
PAGER = {
    "green": ("The USGS expects little or no damage.", "L’USGS attend peu ou pas de dégâts."), "yellow": ("The USGS expects some damage nearby.", "L’USGS attend quelques dégâts autour."),
    "orange": ("The USGS expects serious damage.", "L’USGS attend des dégâts importants."), "red": ("The USGS expects very heavy damage.", "L’USGS attend des dégâts très lourds."),
    None: ("No estimate of the damage was published.", "Aucune estimation des dégâts n’a été publiée."),
}
KIND = {"TC": ("Cyclone", "Cyclone"), "FL": ("Floods", "Inondations"), "VO": ("Volcano alert", "Alerte volcanique"), "DR": ("Drought", "Sécheresse"), "WF": ("Wildfire", "Feu de forêt")}
COLOUR = {"Orange": ("orange", "orange"), "Red": ("red", "rouge"), "Green": ("green", "verte")}


def km(x1, y1, x2, y2):
    a, b = math.radians(y1), math.radians(y2)
    h = math.sin((b - a) / 2) ** 2 + math.cos(a) * math.cos(b) * math.sin(math.radians(x2 - x1) / 2) ** 2
    return 12742 * math.asin(math.sqrt(min(1, h)))


def both(name):
    return tuple(name) if isinstance(name, list) else (name, name)


def near(name):
    """'de Kiruna', 'd’Escondida', 'du mouillage de Taboneo', for a French sentence."""
    word = re.split(r"[ ’]", name)[0]                   # a common name is written small, Port Hedland is not one
    if word in ("le", "la", "l"):
        return f"du {name[3:]}" if word == "le" else f"de {name}"
    if word in ("terminal", "mouillage", "champ", "port", "canal"):
        return f"du {name}"
    if word in ("île", "usine", "embouchure"):
        return f"de l’{name}"
    if word in ("baie", "mine", "fonderie", "raffinerie"):
        return f"de la {name}"
    first = unicodedata.normalize("NFD", name[0]).encode("ascii", "ignore").decode().lower()
    return f"d’{name}" if first in "aeiouy" else f"de {name}"


def said(words):
    """'a copper mine' and 'mine de cuivre'."""
    en, fr = (w if w[1:2].isupper() else w[0].lower() + w[1:] for w in words)
    return f"{'an' if en[0] in 'aeiou' or en[:3] == 'LNG' else 'a'} {en}", fr


def line(name):
    """The name of a pipeline inside a sentence, 'the Kirkuk to Ceyhan pipeline' and 'l’oléoduc Kirkouk à Ceyhan'."""
    en, fr = both(name)
    first = fr.split()[0].lower()
    article = {"oléoduc": "l’", "ligne": "la ", "branche": "la ", "réseau": "le ", "système": "le "}.get(first)
    return (f"the {en}" if re.search(r"pipeline|line\b|system|mainline", en, re.I) else f"the {en} pipeline"), (article + fr[0].lower() + fr[1:] if article else f"l’oléoduc {fr}")


def places(web):
    """Every mine, field, plant, port and pipeline of the map. {n: two names, what: two words, c: country, ch: map, tok: raw material, at: points, z: size}."""
    read = lambda name: json.loads((Path(web) / name).read_text(encoding="utf-8"))
    book, out = read("sites.json"), []
    for chain, rows in book["sites"].items():
        for s in rows:
            stage = int((s["s"][-1] if s["k"] == "plant" else s["s"][0])[1]) - 1
            out.append(dict(n=both(s["n"]), what=said(book["words"][s["nm"]]), c=s["c"], ch=chain, tok=TOKEN[chain][stage], at=[(s["x"], s["y"])], z=s["z"], mine=s["k"] in ("mine", "field"), kind="site"))
    seen = {}
    for r in read("all.json")["routes"]:
        if r.get("land") or r.get("pn"):
            continue
        for side, country in ((r["lp"], r["o"]), (r["dp"], r["d"])):
            for name, x, y, *_ in side:
                key = (both(name)[0], round(x, 1), round(y, 1))
                size = r.get("w") or 0
                if key not in seen or seen[key]["z"] < size:
                    seen[key] = dict(n=both(name), what=("a port", "un port"), c=country, ch=r["ch"], tok=TOKEN[r["ch"]][int(r["st"][1]) - 1], at=[(x, y)], z=size, mine=False, kind="port")
    out += [dict(p, z=min(1, p["z"] * 20)) for p in seen.values() if p["z"] > .0005]
    for p in read("pipes.json"):
        points = []
        for (x1, y1), (x2, y2) in zip(p["l"], p["l"][1:]):
            n = max(1, round(km(x1, y1, x2, y2) / 30))
            points += [(x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n) for i in range(n + 1)]
        out.append(dict(n=line(p["n"]), label=both(p["n"]), what=("", ""), c=p["c"][0], ch="oil", tok="oil", at=points, z=min(1, (p.get("q") or 200) / 2000), mine=False, kind="pipe"))
    gate = next((g for g in read("places.json")["g"] if g["k"] == "panama"), None)
    if gate:
        out.append(dict(n=("the Panama Canal", "canal de Panama"), label=("Panama Canal", "canal de Panama"), what=("which runs on fresh water", "qui vit d’eau douce"), c="PA", ch="freight", tok="freight", at=[(gate["x"], gate["y"])], z=1, mine=False, kind="canal"))
    return out


def around(x, y, reach, book):
    """[(km, place)] of the places within reach, the nearest first."""
    found = [(min(km(x, y, *q) for q in p["at"]), p) for p in book if any(abs(q[1] - y) * 111 < reach + 1 for q in p["at"])]
    return sorted((f for f in found if f[0] <= reach), key=lambda f: f[0])


def others(rows):
    """Two sentences that name the next places, or nothing."""
    short = lambda p: tuple(n.split(",")[0] for n in p["n"])
    names = [n for n in dict.fromkeys(short(p) for _, p in rows[1:]) if n != short(rows[0][1])][:3]
    if not names:
        return "", ""
    join = lambda l, w: ", ".join(l[:-1]) + (f" {w} " if len(l) > 1 else "") + l[-1]
    en, fr = join([n[0] for n in names], "and"), join([n[1] for n in names], "et")
    return f" {en[0].upper() + en[1:]} {'are' if len(names) > 1 else 'is'} also within reach.", f" {fr[0].upper() + fr[1:]} {'sont' if len(names) > 1 else 'est'} aussi à portée."


def card(key, day, x, y, rows, title, text, source, big, why=("the damage is not known yet", "les dégâts ne sont pas encore connus")):
    """An event in the form that the map reads."""
    tokens = list(dict.fromkeys(p["tok"] for _, p in rows))[:3]
    return dict(id=key, d=day, t=title, x=text, p=[round(x, 2), round(y, 2)], at=list(rows[0][1].get("label") or rows[0][1]["n"]), c=rows[0][1]["c"], ch=list(dict.fromkeys(p["ch"] for _, p in rows if p["ch"]))[:4] if big else [],
                push=[[t, "0", list(why)] for t in tokens], src=[source])


def decimal(v, fr=False):
    return f"{v:.1f}".replace(".", "," if fr else ".")


def quakes(feed, book, today):
    """The earthquakes of the last month that struck close enough to a place of the map."""
    out = []
    for f in feed.get("features") or []:
        p, (x, y, deep, *_) = f["properties"], (f["geometry"]["coordinates"] + [0])[:4]
        mag, day = p.get("mag"), datetime.fromtimestamp(p["time"] / 1000, timezone.utc).date()
        if mag is None or p.get("type", "earthquake") != "earthquake" or (today - day).days > DAYS:
            continue
        reach = next((r for m, r in REACH if mag >= m), 0) * (.5 if (deep or 0) > 120 else 1)
        rows = around(x, y, reach, book) if reach else []
        if mag < 5:                                    # a light one only matters under a mine
            rows = [r for r in rows if r[1]["mine"]]
        if not rows:
            continue
        d, site = rows[0]
        more, text = others(rows), PAGER.get(p.get("alert"), PAGER[None])
        what = [f", {w}," if w else "" for w in site["what"]]
        out.append((mag + (1 if p.get("alert") in ("orange", "red") else 0), card(f["id"], day.isoformat(), x, y, rows,
            [f"Earthquake of magnitude {decimal(mag)} near {site['n'][0]}", f"Séisme de magnitude {decimal(mag, True)} près {near(site['n'][1])}"],
            [f"The centre was {max(1, round(d))} km from {site['n'][0]}{what[0]} and {max(1, round(deep or 1))} km deep.{more[0]} {text[0]}", f"Le centre était à {max(1, round(d))} km {near(site['n'][1])}{what[1]} et à {max(1, round(deep or 1))} km de profondeur.{more[1]} {text[1]}"],
            ["USGS", day.isoformat(), p["url"]], mag >= 6 or p.get("alert") in ("orange", "red"))))
    return [c for _, c in sorted(out, key=lambda z: -z[0])]


def text_of(item, path):
    node = item.find(path, GD)
    return (node.text or "").strip() if node is not None else ""


def storms(raw, book, today):
    """The cyclones, floods, volcanoes, droughts and fires of GDACS that are near a place of the map."""
    out = []
    for item in ET.fromstring(raw).iter("item"):
        kind, level, when = text_of(item, "gdacs:eventtype"), text_of(item, "gdacs:alertlevel"), text_of(item, "gdacs:todate") or text_of(item, "gdacs:fromdate")
        try:
            day = datetime.strptime(re.sub(r"\s+(GMT|UTC|[+-]\d{4})$", "", when), "%a, %d %b %Y %H:%M:%S").date()
            x, y = float(text_of(item, "geo:Point/geo:long")), float(text_of(item, "geo:Point/geo:lat"))
        except ValueError:
            continue
        speed = item.find("gdacs:severity", GD)
        wind = float(speed.get("value") or 0) if speed is not None else 0
        if kind not in KIND or level not in COLOUR or (today - day).days > DAYS or level == "Green" and not (kind == "TC" and wind >= STORM):
            continue
        rows = [r for r in around(x, y, ROUND[kind], book) if kind != "DR" or r[1]["kind"] in ("site", "canal")]      # a drought stops a mine or the canal, not a seaport
        if not rows:
            continue
        d, site = rows[0]
        more, name = others(rows), re.sub(r"-\d+$", "", text_of(item, "gdacs:eventname")).title()
        en, fr = (f"{w} {name}" if kind == "TC" and name else w for w in KIND[kind])
        gust = (f" Its winds reached {round(wind)} km an hour.", f" Ses vents ont atteint {round(wind)} km à l’heure.") if kind == "TC" and wind else ("", "")
        what = [f", {w}" if w else "" for w in site["what"]]
        out.append(card(f"{kind.lower()}{text_of(item, 'gdacs:eventid')}", min(day, today).isoformat(), x, y, rows,
            [f"{en} near {site['n'][0]}", f"{fr} près {near(site['n'][1])}"],
            [f"The alert of GDACS is {COLOUR[level][0]}. Its centre was {max(1, round(d))} km from {site['n'][0]}{what[0]}.{gust[0]}{more[0]}", f"L’alerte de GDACS est {COLOUR[level][1]}. Son centre était à {max(1, round(d))} km {near(site['n'][1])}{what[1]}.{gust[1]}{more[1]}"],
            ["GDACS", min(day, today).isoformat(), text_of(item, "link") or "https://www.gdacs.org"], level != "Green", *([("water may run short", "l’eau peut manquer")] if kind == "DR" else [])))
    return out


def leaders(answer):
    """{country: {"gov" or "state": [key, English name, French name, day]}}, the last one who took office when Wikidata gives two."""
    out = {}
    for row in answer["results"]["bindings"]:
        v = {k: x["value"] for k, x in row.items()}
        if not v.get("en") and not v.get("fr"):
            continue
        new = [v["p"].rsplit("/", 1)[-1], v.get("en") or v["fr"], v.get("fr") or v["en"], (v.get("start") or "")[:10]]
        old = out.setdefault(v["iso"], {}).get(v["role"])
        if old is None or new[3] > old[3]:
            out[v["iso"]][v["role"]] = new
    return out


def changes(before, now, known, today):
    """Adds to the changes already told those of this night. The first night only learns the names."""
    out = [c for c in known if (today - date.fromisoformat(c["seen"])).days <= NEW]
    for iso, roles in now.items() if before else ():
        for role, new in roles.items():
            old = before.get(iso, {}).get(role)
            if old and old[0] != new[0]:
                out = [c for c in out if (c["c"], c["role"]) != (iso, role)] + [dict(c=iso, role=role, q=new[0], n=new[1:3], was=old[1:3], d=new[3] or today.isoformat(), seen=today.isoformat())]
    return out


def load(path):
    path = Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def update(path, web, today, get=requests.get):
    """Reads the three feeds, writes what they say in data/alerts.json and gives it back."""
    kept, head = load(path), {"User-Agent": AGENT}
    book = places(web)

    def read(name, ask):
        try:
            return ask()
        except Exception as exc:                       # one feed that fails must not stop the page
            log.warning("%s was not read, %s", name, exc)

    def ask(url, **more):
        r = get(url, timeout=60, headers=head, **more)
        r.raise_for_status()
        return r

    if (rows := read("the earthquakes", lambda: quakes(ask(QUAKES).json(), book, today))) is not None:
        kept["quakes"] = rows[:MOST]
    if (rows := read("the alerts of GDACS", lambda: storms(ask(ALERTS).content, book, today))) is not None:
        first = {r["id"]: r for r in kept.get("storms") or [] if r["id"][:2] != "dr"}      # a storm leaves the feed after a few days, a drought stays in it
        kept["storms"] = sorted({**first, **{r["id"]: r for r in rows}}.values(), key=lambda r: r["d"], reverse=True)[:MOST]
    if now := read("the leaders", lambda: leaders(ask(PEOPLE, params=dict(query=ASK, format="json")).json())):
        kept["changes"] = changes(kept.get("leaders"), now, kept.get("changes") or [], today)
        kept["leaders"] = {**(kept.get("leaders") or {}), **now}
    Path(path).write_text(json.dumps(kept, ensure_ascii=False, sort_keys=True, indent=0) + "\n", encoding="utf-8")
    return kept


def plain(name):
    return set(re.findall(r"[a-z]{3,}", unicodedata.normalize("NFD", name).encode("ascii", "ignore").decode().lower()))


def page(kept, web, today):
    """(alerts of the month, leaders that the map does not know yet)."""
    fresh = lambda r: (today - date.fromisoformat(r["d"])).days <= DAYS
    book = json.loads((Path(web) / "countries.json").read_text(encoding="utf-8"))
    rows = sorted([r for k in ("quakes", "storms") for r in kept.get(k) or [] if fresh(r)], key=lambda r: r["d"], reverse=True)
    told = []
    for c in kept.get("changes") or []:
        who = (book["c"].get(c["c"]) or {}).get("who") or {}
        if not (c["seen"] <= book["asof"] or plain(both(who.get("n") or "")[0]) & plain(c["n"][0])):        # the page of the country already has this name
            told.append({k: c[k] for k in ("c", "role", "n", "was", "d")})
    return rows, told
