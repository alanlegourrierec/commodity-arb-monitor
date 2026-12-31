"""News, sorted by the price it moves and put on the map when it has a place.

Two layers. The events are read and typed by hand in data/news.json, each with its source, its place and the prices it
pushes. The headlines come every night from the RSS feeds of the trade press. A rule reads what a headline is about and
which way it pushes the price, and keeps it only when both are plain. CHAIN then carries the push along the production
chain, the energy bill and the shipping lanes. That is what the page calls indirect.

A push is +1 when the price should rise and -1 when it should fall, everything else being equal.
"""

import json
import logging
import re
import xml.etree.ElementTree as ET
import zlib
from datetime import date, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path

import requests

from . import places

log = logging.getLogger(__name__)

AGENT = "commodity-arb-monitor (+https://github.com/alanlegourrierec/commodity-arb-monitor)"
FEEDS = [
    ("Hellenic Shipping News", "https://www.hellenicshippingnews.com/category/oil-energy/feed/"),
    ("Hellenic Shipping News", "https://www.hellenicshippingnews.com/category/commodities/feed/"),
    ("Hellenic Shipping News", "https://www.hellenicshippingnews.com/category/dry-bulk-market/feed/"),
    ("Hellenic Shipping News", "https://www.hellenicshippingnews.com/feed/"),
    ("gCaptain", "https://gcaptain.com/feed/"),
    ("OilPrice", "https://oilprice.com/rss/main"),
    ("Rigzone", "https://www.rigzone.com/news/rss/rigzone_latest.aspx"),
    ("LNG Prime", "https://lngprime.com/feed/"),
    ("Seatrade Maritime", "https://www.seatrade-maritime.com/rss.xml"),
    ("Mining Weekly", "https://www.miningweekly.com/page/home/feed"),
    ("GMK Center", "https://gmk.center/en/feed/"),
    ("Eurometal", "https://eurometal.net/feed/"),
    ("The Northern Miner", "https://www.northernminer.com/feed/"),
    ("Splash247", "https://splash247.com/feed/"),
    ("EIA", "https://www.eia.gov/rss/todayinenergy.xml"),
]
KEEP_DAYS = 10             # headlines kept in data/news_feed.json
SHOW_DAYS = 7              # headlines shown on the page
EVENT_DAYS = 35            # an event typed by hand leaves the page after that
MAX_BYTES = 3_000_000

# ---- what a headline is about

MARKETS = ("crude", "diesel", "gasoline", "gas", "coal", "coking", "ore", "steel", "alloys", "copper", "aluminium", "zinc", "nickel",
           "cobalt", "tin", "lithium", "tankers", "product-tankers", "lng-carriers", "dry-bulk")

# A topic is a market of the site, or a link of its chain such as a strait, a refinery or bauxite.
TOPICS = {name: re.compile(pattern) for name, pattern in {
    "crude": r"\b(crude(?! (?:tanker|carrier|steel))|brent|wti|murban|opec\+?|aramco|petroleum|rig count|rigs"
             r"|(?<!fuel )(?<!palm )(?<!sunflower )(?<!heating )(?<!olive )(?<!s-)oil"
             r"(?! products?\b)(?! tankers?\b)(?! and gas\b)(?! & gas\b)(?! storage deal)(?! refiner))\b",
    "diesel": r"\b(diesel|gasoil|distillates?|jet fuel|kerosene|heating oil|oil products?|fuel (?:prices?|supplies|stocks|shortages?))\b",
    "gasoline": r"\b(gasoline|petrol|naphtha|rbob)\b",
    "refinery": r"(?<!alumina )(?<!bauxite )(?<!nickel )(?<!cobalt )(?<!zinc )(?<!copper )(?<!lithium )(?<!lead )(?<!tin )(?<!gold )(?<!sugar )\b(refiner(?:y|ies|s)|refining)\b",
    "usgas": r"\b(henry hub|(?:us|u\.s\.) (?:natural gas|natgas|nat gas|gas)(?! export))\b",
    "gas": r"\b(lng|flng|natural gas|natgas|gas (?:prices?|storage|production|exports?|imports?|demand|suppl(?:y|ies)|flows?)"
           r"|europe(?:an)? gas|ttf|jkm|gazprom|qatarenergy|ras laffan)\b",
    "coal": r"\b(?<!coking )(?<!met )(?<!metallurgical )(?<!anthracite )coal\b",
    "coking": r"\b(coking coal|met coal|metallurgical coal)\b",
    "ore": r"\b(iron[- ]ore|simandou|pilbara|iron pellets?)\b",
    "scrap": r"\b(ferrous scrap|steel scrap|scrap(?= .*(?:turk|steel)))\b",
    "steel": r"\b(steel|steelmakers?|hot[- ]rolled|hrc|rebar|billets?|slabs?|nucor|arcelormittal|arvedi|salzgitter|thyssenkrupp|baosteel|posco)\b",
    "copper": r"\b(copper|codelco|grasberg|los bronces|escondida|cobre panam[aá]|antamina|kamoa)\b",
    "aluminium": r"\b(aluminium|ega|qatalum|mozal)\b",
    "alumina": r"\b(alumina|bauxite)\b",
    "alloys": r"\b(manganese|chrome|chromium|ferrochrome|silicomanganese)\b",
    "zinc": r"\b(zinc)\b",
    "nickel": r"\b(nickel)\b",
    "cobalt": r"\b(cobalt)\b",
    "tin": r"\b(tin(?= (?:prices?|mine|mines|ore|exports?|output|smelters?|supply|market|shipments?))|(?:refined|indonesian?|indonesia's|wa state|myanmar) tin)\b",
    "lithium": r"\b(lithium|spodumene)\b",
    "tankers": r"\b(vlccs?|suezmax(?:es)?|aframax(?:es)?|(?:crude|dirty|oil) tankers?|tanker (?:rates?|freight|market|capacity|earnings)|tanker and (?:dry )?bulk)\b",
    "product-tankers": r"\b((?:product|clean) tankers?|lr2s?|mr (?:tankers?|rates?))\b",
    "lng-carriers": r"\b(lng (?:carriers?|shipping|freight|fleet|tankers?|rates?))\b",
    "dry-bulk": r"\b(baltic dry index|dry bulk|capesizes?|panamax(?:es)?|supramax(?:es)?|bulk carriers?|bulkers?)\b",
    "hormuz": r"\b(hormuz|persian gulf|gulf (?:maritime|shipping|security|of oman)|across the gulf|iraqi waters|fujairah port"
              r"|off (?:the )?(?:coast of )?(?:uae|oman|sohar|iraq|basrah?|qatar|kuwait|bahrain|iran|fujairah))\b",
    "redsea": r"\b(red sea|houthis?|bab[- ]el[- ]mandeb|suez canal|yanbu|jazan|gulf of aden|off (?:the )?(?:coast of )?(?:yemen|djibouti|eritrea|jeddah))\b",
    "panama": r"\bpanama canal\b",
    "rhine": r"\brhine\b",
    "shadow": r"\bshadow fleet\b",
    "china": r"\b(china(?:'s|s)?|chinese) (?:property|construction|stimulus|economy|manufacturing|factory|pmi)\b",
}.items()}
LANES = ("hormuz", "redsea", "panama", "rhine", "shadow")
SHIPS = ("tankers", "product-tankers", "lng-carriers", "dry-bulk")

# ---- which way it goes

# Company, finance and conference news, explainers and tariffs. None of them says plainly where a price goes.
SKIP = re.compile(
    r"\b(podcast|webinar|opinion|q&a|sponsored|symposium|interview|shares?|stake|ipo|buyback|takeover|bidder|bids? (?:for|submitted)|explor(?:es|ing)|roadmap|gasification|acqui\w+|merger"
    r"|charter|newbuild\w*|auction|appoints?|promotes|ceo|president|financing|loan|lawsuit|settlement|invest(?:s|ed|ing|ments?)?|funding"
    r"|spa|offtake|supply (?:deal|agreement|contract)|\d+-year|signs?|inks|contract|construction of|ship ?building|scholarship|salary"
    r"|stainless|pipes?|galvani[sz]ed|wire rods?|coated|green steel|tariffs?|dut(?:y|ies)|anti-dumping|countervailing|cbam"
    r"|index report|profit statement|average profit|revenue|earnings|spending|net[- ]long|speculators|roundup|review of|things to"
    r"|evolution of|looking ahead|predictions|top \d|results and|week \d+|sees growth|may benefit|storage capacity|maintenance|sector outlook"
    r"|outlook (?:for )?20\d\d|by 20(?:29|[3-9]\d)|next decade)\b"
    r"|(?:^|[?:] )(?:what|how|why|where|who|when)\b|^(?:can|is|are|will|does|do|should|could|has|have)\b.*\?|\?$")
SMALL = re.compile(r"\b0\.\d+ ?%")                       # a move under one per cent says nothing
LEVEL_OF_INDEX = re.compile(r"\bbaltic\b.*\b\d{3,}\b")     # the daily Baltic levels are licensed, so they stay out
FLAT = re.compile(r"\b(mixed|steady|flat|unchanged|swings?|little changed|narrow range|stable|stuck|stagnates?|hinges?|diverg\w+|uncertain|either way)\b")
NOT = re.compile(r"\b(dismiss\w*|den(?:y|ies|ied)|rejects?|averts?|averted|rules? out|near miss|no immediate|wants? to stop|hopes? fade|collaps\w+|fails?|stalls?|unlikely)\b")
BREAKS = re.compile(r"\s*(?:[,;:?|]| - | [–—] |\b(?:as|amid|after|despite|with|while|but|on|due to|because|following|offset(?:s|ting)?|outweighs?|over(?! \d)|from)\b)\s*")

UP = r"rises?|rose|rising|jump(?:s|ed)?|climb(?:s|ed)?|gain(?:s|ed)?|surg(?:e|es|ed|ing)|soar(?:s|ed|ing)?|rall(?:y|ies|ied)|rebound(?:s|ed)?" \
     r"|recover(?:s|ed|ing|y)?|spikes?|spiked|pops?|popped|increas(?:e|es|ed|ing)|grow(?:s|th|ing)?|grew|widen(?:s|ed)?|higher|upward|advances?" \
     r"|tops|topped|boost(?:s|ed|ing)?|lift(?:s|ed)?|rais(?:e|es|ed)|buoy(?:s|ed)?|strengthen(?:s|ed)?|adds?|added|doubl(?:e|es|ed)|bullish|up"
DOWN = r"falls?|fell|falling|fallen|drop(?:s|ped|ping)?|slip(?:s|ped)?|slides?|slid|declin(?:e|es|ed|ing)|dip(?:s|ped)?|sinks?|sank|tumbl(?:e|es|ed)" \
       r"|plung(?:e|es|ed)|lower|downward|retreat(?:s|ed)?|eas(?:e|es|ed|ing)|slump(?:s|ed)?|weaken(?:s|ed|ing)?|los(?:e|es|ing)|shrinks?|shrank" \
       r"|cuts?|cutting|reduc(?:e|es|ed)|curb(?:s|ed)?|narrow(?:s|ed)?|halv(?:e|es|ed)|slow(?:s|ed|ing)?|dries up|dried up|bearish|down"
MOVES = re.compile(rf"\b(?:(?P<up>{UP})|(?P<down>{DOWN}))\b")
# Said of a level and not of a move, so they only count when nothing else in the clause moves.
LEVELS = re.compile(r"\b(?:(?P<up>elevated|highs?|highest|records?|above \$?\d+)|(?P<down>lows?|lowest|subdued|under pressure|below \$?\d+))\b")

OBJECTS = [(name, re.compile(rf"\b(?:{words})\b")) for name, words in (
    ("price", r"prices?|futures|premiums?|rates?|costs?|index|gains?"),
    ("supply", r"output|production|producing|pumping|exports?|exporting|shipments?|suppl(?:y|ies)|loadings?|capacity|rigs?|rig count|quotas?|flows?|transits?|traffic|draft"),
    ("demand", r"demand|imports?|importing|consumption|buying|purchases|orders"),
    ("stocks", r"stocks?|stockpiles?|inventor(?:y|ies)|storage|surplus|glut"),
    ("other", r"deficit|regulations?|safety|fees?|value|taxes|concerns|fears|rupee|dollar|tensions|laws?"),
)]
SIGN = {"price": 1, "supply": -1, "demand": 1, "stocks": -1}
# "Oil slips" is a price. "Slips" said of anything else is not, so only these words may stand between the two.
FILLER = re.compile(r"(?:\s*\b(?:to|trade|heads?|for|first|second|third|weekly|monthly|daily|seen|set|could|may|might|will|would|is|are|market"
                    r"|markets|remains?|at|near|end|year|edges?|further|again|sharply|slightly|likely|expects?|expected|a|extends?|start"
                    r"|continues?|over|\d+-(?:day|week|month|year))\b)*\s*")
PUSHERS = re.compile(r"\b(?:buoy|boost|lift|support)(?:s|ed)?\b(?:\s+\w+){0,3}\s*$")

# Phrases that settle the matter on their own.
PHRASES = [(re.compile(p), stage, push) for p, stage, push in (
    (r"\bsnaps? .*\b(?:rally|gains?|winning|advance)", "Price", -1),
    (r"\bsnaps? .*\b(?:los\w+|declines?|slide|slump|drop)", "Price", 1),
    (r"\b(?:prices?|futures) .*\babove\b", "Price", 1),
    (r"\bdriv(?:e|es|ing) up .*\b(?:costs?|rates?|prices?)", "Price", 1),
    (r"\bmarket (?:is |remains? |still )?tight|\bsuppl(?:y|ies) (?:is |are |remains? )?tight|\btight(?:er|ening)? (?:supply|market)", "Balance", 1),
    (r"\bsupply pressure|\boversuppl|\bsurplus\b(?!.*\b(?:narrow|shrink|ease|eases))|\bglut\b", "Balance", -1),
    (r"\b(?:rais|increas|expand|lift)\w* .*\bquotas?\b", "Policy", -1),
    (r"\b(?:cut|reduc|lower|shrink|tighten)\w* .*\bquotas?\b", "Policy", 1),
    (r"\bballasters? (?:build|rise|grow)", "Supply", -1),
    (r"\bexpand\w* .*\bdemand\b", "Demand", 1),
    (r"\bseeks? .*\b(?:cargo|cargoes|tender)", "Demand", 1),
    (r"\bfirst (?:\w+ )?cargo|\bback online|\breturns? to service", "Supply", -1),
)]
LESS = re.compile(r"\b(halt(?:s|ed)?|suspend(?:s|ed)?|suspension|shut(?:s|down|downs|ting)?|closures?|closes?|outages?|force majeure"
                  r"|attack(?:s|ed)?|struck|trapped|hit (?:off|by|near|across|in (?:the )?(?:gulf|strait|red sea))"
                  r"|hits? (?:an? |the |another )?(?:\w+ )?(?:ships?|tankers?|vessels?|carriers?|bulkers?)|ablaze|blaze|fire|explosions?|blasts?|blockade|bans?|banned|bars|sanctions?|blacklist(?:s|ed)?"
                  r"|disrupt(?:s|ed|ion|ions)?|delays?|delayed|stranded|piles? up|divert(?:s|ed)?|droughts?|low water|floods?|cyclone"
                  r"|hurricane|shortages?|crunch|threat(?:s|en|ens)?|risks?|seizes?|seized|evacuat\w+|(?:shipping|security) crisis|embargo|bottlenecks?|strikes?"
                  r"|cap(?:s|ped)?(?= .*\b(?:transits?|output|exports?|production)))\b")
FORCE = re.compile(r"\b(attack(?:s|ed)?|struck|fire|blaze|explosions?|blasts?|sanctions?|blockade|drones?)\b")
MORE = re.compile(r"\b(restart(?:s|ed)?|resum(?:e|es|ed|ption)|reopen(?:s|ed|ing)?|ramp(?:s|ed|ing)?[- ]up|commission(?:s|ed)|expan(?:d|ds|ded|sion)"
                  r"|ceasefire|truce|peace|bypass|workaround|lifts? (?:the )?(?:ban|sanctions|force majeure|curbs))\b")


BACK = re.compile(r"\b(restart(?:s|ed)?|resum(?:e|es|ed|ption)|reopen(?:s|ed|ing)?|ceasefire|truce|lifts? (?:the )?(?:ban|sanctions|force majeure|curbs))\b")


def tidy(title):
    text = title.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').lower()
    return re.sub(r"\s+", " ", text.replace("aluminum", "aluminium")).strip()


def _gap(a, b):
    return max(a[0] - b[1], b[0] - a[1], 0)


def _move(clause, words, topic):
    """(stage, push) of the first move in a clause, read on the noun it is closest to."""
    m = words.search(clause)
    if not m:
        return None
    up = 1 if m.group("up") else -1
    near = [(_gap(m.span(), n.span()), name, n.start() < m.end() and m.start() < n.end()) for name, rx in OBJECTS for n in rx.finditer(clause)]
    if near:                                               # "gain" is both a move and a price, so another noun comes first
        name = min([x for x in near if not x[2]] or near)[1]
        if name == "other":
            return None
        return name.capitalize(), up * SIGN[name]
    said = [n for n in TOPICS[topic].finditer(clause)] if topic else []
    if any(FILLER.fullmatch(clause[n.end():m.start()]) for n in said if n.end() <= m.start()) or (
            up > 0 and any(PUSHERS.search(clause[:n.start()]) for n in said)):
        return "Price", up
    return None


def _event(clause):
    less, more = LESS.search(clause), MORE.search(clause)
    if bool(less) == bool(more):
        return None
    return "Supply", 1 if less else -1


def read_clause(clause, topic=None):
    """(stage, push) of one clause, or None. Without a topic the clause has to name what moves."""
    if FLAT.search(clause):
        return None
    for rx, stage, push in PHRASES:
        if rx.search(clause):
            return stage, push
    move, event = _move(clause, MOVES, topic), _event(clause)
    if move and event and move[1] != event[1]:
        return None                                        # two forces in one clause, so nothing is plain
    return move or event or _move(clause, LEVELS, topic)


def read(title):
    """{topic: (stage, push)} for what can be read in a headline."""
    text = tidy(title)
    if SKIP.search(text) or SMALL.search(text) or LEVEL_OF_INDEX.search(text):
        return {}
    clauses = [c for c in BREAKS.split(text) if c]
    about = [{t for t, rx in TOPICS.items() if rx.search(c)} for c in clauses]
    end = next((i for i, c in enumerate(clauses) if NOT.search(c)), len(clauses))      # nothing is read past a denial
    out = {}
    for topic in {t for a in about for t in a}:
        own = [i for i, a in enumerate(about) if topic in a]
        if FLAT.search(clauses[own[0]]):
            continue
        found = next((r for r in (read_clause(clauses[i], topic) for i in own if i < end) if r), None)
        if not found:                                      # the clause after it may say why, or an attack in the one before
            after = [i for i in range(own[-1] + 1, end) if not about[i]]
            found = next((r for r in (read_clause(clauses[i]) or read_clause(f"{clauses[own[-1]]} {clauses[i]}", topic) for i in after)
                          if r and r[0] != "Price"), None)          # a price in a clause of its own is the price of something else
            first = TOPICS[topic].search(clauses[own[0]]).start()
            if not found and own[0] < end and len(clauses[own[0]][:first].split()) < 4:
                found = next((r for r in (_event(clauses[i]) for i in range(own[0]) if not about[i] and FORCE.search(clauses[i]))
                              if r), None)
        if topic == "steel" and found and found[0] == "Demand" and not re.search(r"\b(?:demand|consumption|orders|buying)\b", text):
            continue                                       # steel is walled in, so fewer imports lift one price and not the other
        if found:
            out[topic] = found
    if "usgas" in out or ("lng-carriers" in out and out.get("gas", ("",))[0] == "Price"):
        out.pop("gas", None)                               # a US price says nothing about Europe, a ship's rate nothing about gas
    return out


# ---- where the push goes next

REFINED = "Crude is most of what a refinery pays for."
STOPPED = "A refinery that stops makes no fuel and buys no crude."
BUNKERS = "Fuel is a large part of a voyage, and bunkers follow crude."
MILLS = "Mills buy ore and coking coal for the steel they make."
CARGOES = "Fewer cargoes leave more ships without work, and more cargoes employ them."
STRAIT = "The Gulf ships it through Hormuz."
RISK = "War risk cover and detours are paid on top of the freight."
AROUND = "Ships that avoid the Red Sea go round Africa, and a longer trip ties up more ships."
CANAL = "US cargoes to Asia go round Africa when the canal is full, which ties up the ship for longer."
BARGES = "Barges carry it on the Rhine and load less when the water is low."
CHINA = "China uses about half of what the world makes."

# (from, to, how it travels, stage, why).
#   price  the push goes on as it is
#   cost   the same, for a move of the price itself and nothing else
#   pull   the activity counts, since a mill that makes less steel lifts the price of steel and buys less ore
#   flow   the same, for tonnes only, since a ship cares about the cargo and not about its price
CHAIN = [
    ("crude", "diesel", "price", "Raw material", REFINED),
    ("crude", "gasoline", "price", "Raw material", REFINED),
    ("crude", "tankers", "cost", "Bunkers", BUNKERS),
    ("crude", "product-tankers", "cost", "Bunkers", BUNKERS),
    ("crude", "dry-bulk", "cost", "Bunkers", BUNKERS),
    ("refinery", "diesel", "price", "Refining", STOPPED),
    ("refinery", "gasoline", "price", "Refining", STOPPED),
    ("refinery", "crude", "pull", "Refining", STOPPED),
    ("gas", "coal", "price", "Substitute", "Power plants burn more coal when gas is dear."),
    ("gas", "aluminium", "price", "Energy", "Gas often sets the price of power in Europe, and power is about a third of the cost of a smelter."),
    ("gas", "steel", "price", "Energy", "Electric furnaces pay for power and rolling mills burn gas."),
    ("gas", "lng-carriers", "flow", "Cargoes", CARGOES),
    ("coal", "aluminium", "price", "Energy", "Most Chinese smelters run on coal power."),
    ("coal", "dry-bulk", "flow", "Cargoes", CARGOES),
    ("coking", "steel", "price", "Raw material", "A blast furnace needs coking coal to make iron."),
    ("ore", "steel", "price", "Raw material", "A blast furnace turns iron ore into steel."),
    ("ore", "dry-bulk", "flow", "Cargoes", CARGOES),
    ("scrap", "steel", "price", "Raw material", "Electric furnaces melt scrap."),
    ("steel", "ore", "pull", "Demand from mills", MILLS),
    ("steel", "coking", "pull", "Demand from mills", MILLS),
    ("alumina", "aluminium", "price", "Raw material", "Smelters turn alumina into aluminium, and alumina comes from bauxite."),
    ("china", "steel", "price", "Demand", CHINA),
    ("china", "ore", "price", "Demand", CHINA),
    ("china", "copper", "price", "Demand", CHINA),
    ("china", "aluminium", "price", "Demand", CHINA),
    ("hormuz", "crude", "price", "Logistics", STRAIT),
    ("hormuz", "diesel", "price", "Logistics", STRAIT),
    ("hormuz", "gas", "price", "Logistics", "Qatar and Abu Dhabi ship their LNG through Hormuz."),
    ("hormuz", "aluminium", "price", "Logistics", "Gulf smelters ship their aluminium through Hormuz."),
    ("hormuz", "tankers", "price", "Logistics", RISK),
    ("hormuz", "product-tankers", "price", "Logistics", RISK),
    ("redsea", "crude", "price", "Logistics", "Saudi Arabia loads crude at Yanbu, on the Red Sea, to avoid Hormuz."),
    ("redsea", "diesel", "price", "Logistics", "Diesel from the Gulf and India reaches Europe by the Red Sea."),
    ("redsea", "tankers", "price", "Logistics", AROUND),
    ("redsea", "product-tankers", "price", "Logistics", AROUND),
    ("redsea", "dry-bulk", "price", "Logistics", AROUND),
    ("panama", "lng-carriers", "price", "Logistics", CANAL),
    ("panama", "product-tankers", "price", "Logistics", CANAL),
    ("panama", "dry-bulk", "price", "Logistics", CANAL),
    ("rhine", "diesel", "price", "Logistics", BARGES),
    ("rhine", "coal", "price", "Logistics", BARGES),
    ("rhine", "steel", "price", "Logistics", BARGES),
    ("shadow", "crude", "price", "Logistics", "Russian and Iranian crude moves on these ships."),
    ("shadow", "tankers", "price", "Logistics", "A blacklisted ship leaves the open market, so the others earn more."),
]


def activity(stage, push):
    """How busy the topic is, from the push on its price. Output that falls lifts the price and lowers the activity."""
    return {"Supply": -push, "Stocks": 0, "Balance": 0, "Policy": 0}.get(stage, push)


def effects(title):
    """Every price a headline pushes, as {market, push, kind, stage, why}. `said` is what the headline spoke of."""
    found = read(title)
    out = {}
    for topic, (stage, push) in found.items():
        market = "gas" if topic == "usgas" else topic
        if market in MARKETS:
            out[market] = dict(market=market, push=push, kind="direct", stage=stage, why="", topic=topic, said=stage)
    named = {t for t in MARKETS if TOPICS[t].search(tidy(title))}
    for source, target, how, stage, why in CHAIN:
        if source not in found or target in out:
            continue
        lane = source in LANES
        if lane and named and target not in named:
            continue                                       # the headline says which cargo the lane is about
        said, way = found[source]
        if (how == "cost" and said != "Price") or (how == "flow" and said not in ("Supply", "Demand")):
            continue
        push = way if how in ("price", "cost") else activity(said, way)
        if push:
            out[target] = dict(market=target, push=push, kind="direct" if lane and (named or target in SHIPS) else "indirect", stage=stage, why=why,
                               topic=source, said=said)
    return list(out.values())


# ---- the feeds

def parse_feed(content, source, today):
    """[{title, url, source, date}] of an RSS or Atom document. The text is untrusted, so only plain fields are read."""
    if len(content) > MAX_BYTES or b"<!DOCTYPE" in content[:2000].upper() or b"<!ENTITY" in content.upper():
        raise ValueError("not a plain feed")
    out = []
    for item in ET.fromstring(content).iter("item"):
        title, url, when = (" ".join((item.findtext(tag) or "").split()) for tag in ("title", "link", "pubDate"))
        url = re.sub(r"[?&]utm_[^=&#]*=[^&#]*", "", re.sub(r"^http://", "https://", url))
        try:
            day = parsedate_to_datetime(when).date()
        except (TypeError, ValueError):
            continue
        if title and url.startswith("https://") and day <= today + timedelta(days=1):
            out.append(dict(title=title[:220], url=url, source=source, date=min(day, today).isoformat()))
    return out


def load_feed(path):
    path = Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else dict(fetched=None, items=[])


def update_feed(path, today, get=requests.get):
    """Add this morning's headlines to the ones already kept. A feed that fails leaves its older headlines."""
    kept = load_feed(path)
    items = {i["url"]: i for i in kept["items"]}
    answered = 0
    for source, url in FEEDS:
        try:
            r = get(url, timeout=15, headers={"User-Agent": AGENT, "Accept": "application/rss+xml, application/xml, text/xml"})
            r.raise_for_status()
            rows = parse_feed(r.content, source, today)
        except (requests.RequestException, ET.ParseError, ValueError) as exc:
            log.warning("news feed %s failed: %s", url, exc)
            continue
        answered += 1
        log.info("news feed %s: %d headlines", url, len(rows))
        for row in rows:
            items.setdefault(row["url"], row)
    oldest = (today - timedelta(days=KEEP_DAYS)).isoformat()
    # only the headlines a rule can read are kept, which keeps the file small
    rows = sorted((i for i in items.values() if i["date"] >= oldest and effects(i["title"])),
                  key=lambda i: (i["date"], i["title"]), reverse=True)
    out = dict(fetched=today.isoformat() if answered else kept.get("fetched"), feeds=answered, items=rows)
    if answered:
        Path(path).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return out


# ---- what the site shows

CHAINS = {"crude": "oil", "diesel": "oil", "gasoline": "oil", "gas": "gas", "coal": "coal", "coking": "steel", "ore": "steel", "steel": "steel", "alloys": "alloys",
          "copper": "copper", "aluminium": "aluminium", "zinc": "zinc", "nickel": "nickel", "cobalt": "cobalt", "tin": "tin", "lithium": "lithium",
          "tankers": "freight", "product-tankers": "freight", "lng-carriers": "freight", "dry-bulk": "freight"}


KIND = {"production": "p", "logistics": "l", "policy": "d"}
HOME = {"refinery": "oil", "alumina": "aluminium", "scrap": "steel", "hormuz": "oil", "redsea": "oil", "shadow": "oil"}      # topics that are not a market have a map too


def load_events(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _words(title):
    return {w.rstrip("s") for w in re.findall(r"[a-z0-9]+", tidy(title)) if len(w) > 3}


def _alike(a, b, share):
    return len(a & b) / max(1, min(len(a), len(b))) >= share


def maps(push, topics=()):
    """The maps an event is drawn on, those of the markets it touches directly and that of its topic."""
    return sorted({CHAINS[p["m"]] for p in push if p["k"] == "direct"} | {HOME[t] for t in topics if t in HOME})


def assemble(events, feed, today, room=90):
    """The events of the last five weeks and the headlines of the last week, the same story told once.

    A headline that says what a typed event already says adds nothing, and one move of a price is enough for each topic.
    """
    since = lambda days: (today - timedelta(days=days)).isoformat()
    live = []
    for e in sorted(events["events"], key=lambda e: (e["date"], len(e["push"])), reverse=True):
        if since(EVENT_DAYS) <= e["date"] <= today.isoformat():
            push = [dict(m=p["market"], up=p["dir"] == "up", k=p["kind"], s=p["stage"], w=p["why"]) for p in e["push"]]
            live.append(dict(id=e["id"], d=e["date"], t=e["title"], x=e["text"], src=[[e["source"].rsplit(", ", 1)[0], e["date"], e["url"]]], push=push, c=maps(push),
                             **({"p": e["place"][1:], "at": e["place"][0], "g": KIND[e["touches"]]} if e.get("place") else {}), **({"same": e["same"]} if e.get("same") else {})))
    told, links = [_words(f"{e['t']} {e['x']}") for e in live], {e["src"][0][2] for e in live}
    seen, moves, heads = [], set(), []
    for i in sorted(feed.get("items", []), key=lambda i: (i["date"], i["title"]), reverse=True):
        found = effects(i["title"]) if i["date"] >= since(SHOW_DAYS) and i["url"] not in links else []
        words = _words(i["title"])
        price = {f["topic"] for f in found if f["said"] == "Price"}
        if not found or price & moves or any(_alike(words, t, .5) for t in told) or any(_alike(words, s, .6) for s in seen):
            continue
        seen.append(words)
        moves |= price
        push = [dict(m=f["market"], up=f["push"] > 0, k=f["kind"], s=f["stage"], w=f["why"]) for f in found]
        head = dict(id="h" + format(zlib.crc32(i["url"].encode()), "x"), d=i["date"], t=i["title"], src=[[i["source"], i["date"], i["url"]]], push=push, c=maps(push, {f["topic"] for f in found}))
        text = tidy(i["title"])
        spot = places.find(text) if LESS.search(text) or BACK.search(text) else None      # what stops the goods or lets them flow again
        if spot:
            head.update(p=[spot["x"], spot["y"]], at=spot["n"], g=places.touches(text, spot))
        heads.append(head)
        if len(heads) == room:
            break
    return dict(written=events.get("written"), fetched=feed.get("fetched"), events=live, heads=heads, map=[e for e in live + heads if e.get("p") and e["c"]])
