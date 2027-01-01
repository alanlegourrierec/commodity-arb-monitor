"""Prices of the day and forward curves.

Everything is a delayed futures price from TradingView's public scanner, read at the last settlement.
BOARD is the list of prices shown on the site. CURVES are the forward curves that price a cargo for
the day it loads and the day it lands.
"""

import csv
import logging
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests

log = logging.getLogger(__name__)

SCAN = "https://scanner.tradingview.com/{}/scan"
AGENT = {"User-Agent": "Mozilla/5.0"}
MONTHS = "FGHJKMNQUVXZ"

# key, symbol, name, unit, map it belongs to, market of the supply and demand page
BOARD = {
    "Energy": [
        ("brent", "ICEEUR:BRN1!", "Brent crude", "$/bbl", "oil", "crude"),
        ("wti", "NYMEX:CL1!", "WTI crude", "$/bbl", "oil", "crude"),
        ("gasoil", "ICEEUR:ULS1!", "Diesel, Europe", "$/t", "oil", "diesel"),
        ("rbob", "NYMEX:RB1!", "Gasoline, US", "$/gal", "oil", "gasoline"),
        ("ttf", "ICEENDEX:TFM1!", "Gas, Europe (TTF)", "€/MWh", "gas", "gas"),
        ("jkm", "NYMEX:JKM1!", "LNG, Asia (JKM)", "$/MMBtu", "gas", "gas"),
        ("hh", "NYMEX:NG1!", "Gas, US (Henry Hub)", "$/MMBtu", "gas", "gas"),
        ("newc", "ICEEUR:NCF1!", "Coal, Australia", "$/t", "coal", "coal"),
        ("api2", "ICEEUR:ATW1!", "Coal, Europe", "$/t", "coal", "coal"),
        ("api4", "ICEEUR:AFR1!", "Coal, South Africa", "$/t", "coal", "coal"),
    ],
    "Ferrous": [
        ("ore", "COMEX:TIO1!", "Iron ore, China", "$/t", "steel", "ore"),
        ("coking", "SGX:ACF1!", "Coking coal, Australia", "$/t", "steel", "coking"),
        ("hrc_us", "COMEX:HRC1!", "Steel coil, US", "$/st", "steel", "steel"),
        ("hrc_eu", "LME:HN1!", "Steel coil, Europe", "$/t", "steel", "steel"),
        ("hrc_cn", "LME:HC1!", "Steel coil, China export", "$/t", "steel", "steel"),
        ("scrap", "LME:SC1!", "Scrap, Turkey", "$/t", "steel", "steel"),
        ("simn", "ZCE:SM1!", "Silicomanganese, China", "CNY/t", "alloys", "alloys"),
    ],
    "Non-ferrous": [
        ("alu", "LME:AH1!", "Aluminium", "$/t", "aluminium", "aluminium"),
        ("copper", "LME:CA1!", "Copper, London", "$/t", "copper", "copper"),
        ("copper_us", "COMEX:HG1!", "Copper, New York", "$/lb", "copper", "copper"),
        ("zinc", "LME:ZS1!", "Zinc", "$/t", "zinc", "zinc"),
        ("lead", "LME:PB1!", "Lead", "$/t", "zinc", "zinc"),
        ("nickel", "LME:NI1!", "Nickel", "$/t", "nickel", "nickel"),
        ("cobalt", "LME:CO1!", "Cobalt", "$/t", "cobalt", "cobalt"),
        ("tin", "LME:SN1!", "Tin", "$/t", "tin", "tin"),
        ("lithium", "LME:LH1!", "Lithium hydroxide", "$/t", "lithium", "lithium"),
    ],
}

# Forward curves. basis says where a contract sits in time:
#   month    an index or a swap that settles on the average of its month, so it is pinned to the 15th
#   expiry   a future that meets the spot price on the day it expires
# follows names the liquid curve a thin swap moves with on a day it did not trade.
CURVES = {
    "BRENT": dict(exchange="ICEEUR", root="BRN", basis="expiry", unit="$/bbl", label="Brent"),
    "WTI": dict(exchange="NYMEX", root="CL", basis="expiry", unit="$/bbl", label="WTI"),
    "WTI_HOUSTON": dict(exchange="ICEEUR", root="HOU", basis="expiry", unit="$/bbl", label="WTI Houston"),
    "DATED_BRENT": dict(exchange="NYMEX", root="AUB", basis="month", unit="$/bbl", label="Dated Brent", follows="BRENT"),
    "MURBAN": dict(exchange="ICEAD", root="ADM", basis="month", unit="$/bbl", label="Murban"),
    "GASOIL_ICE": dict(exchange="ICEEUR", root="ULS", basis="expiry", unit="$/t", label="Diesel, Europe"),
    "HO": dict(exchange="NYMEX", root="HO", basis="expiry", unit="$/gal", label="Diesel, US"),
    "RBOB": dict(exchange="NYMEX", root="RB", basis="expiry", unit="$/gal", label="Gasoline, US"),
    "TTF": dict(exchange="ICEENDEX", root="TFM", basis="month", unit="€/MWh", label="Gas, Europe"),
    "JKM": dict(exchange="NYMEX", root="JKM", basis="month", unit="$/MMBtu", label="LNG, Asia"),
    "HENRY_HUB": dict(exchange="NYMEX", root="NG", basis="month", unit="$/MMBtu", label="Gas, US"),
    "API2": dict(exchange="ICEEUR", root="ATW", basis="month", unit="$/t", label="Coal, Europe"),
    "API4": dict(exchange="ICEEUR", root="AFR", basis="month", unit="$/t", label="Coal, South Africa"),
    "NEWC": dict(exchange="ICEEUR", root="NCF", basis="month", unit="$/t", label="Coal, Australia"),
    "IRON_ORE_62": dict(exchange="COMEX", root="TIO", basis="month", unit="$/t", label="Iron ore"),
    "COKING_COAL": dict(exchange="SGX", root="ACF", basis="month", unit="$/t", label="Coking coal"),
    "HRC_US": dict(exchange="COMEX", root="HRC", basis="month", unit="$/st", label="Steel coil, US"),
    "HRC_NWE": dict(exchange="LME", root="HN", basis="month", unit="$/t", label="Steel coil, Europe"),
    "HRC_CHINA": dict(exchange="LME", root="HC", basis="month", unit="$/t", label="Steel coil, China"),
    "SCRAP": dict(exchange="LME", root="SC", basis="month", unit="$/t", label="Scrap, Turkey"),
    "SIMN": dict(exchange="ZCE", root="SM", basis="month", unit="CNY/t", label="Silicomanganese, China"),
    "LME_COPPER": dict(exchange="LME", root="CA", basis="expiry", unit="$/t", label="Copper, London"),
    "COMEX_COPPER": dict(exchange="COMEX", root="HG", basis="expiry", unit="$/lb", label="Copper, New York"),
    "LME_ALU": dict(exchange="LME", root="AH", basis="expiry", unit="$/t", label="Aluminium"),
    "MIDWEST_PREMIUM": dict(exchange="COMEX", root="AUP", basis="month", unit="$/lb", label="US aluminium premium"),
    "ALU_DUP_RDM": dict(exchange="COMEX", root="AEP", basis="month", unit="$/t", label="Rotterdam aluminium premium"),
    "JAPAN_PREMIUM": dict(exchange="COMEX", root="MJP", basis="month", unit="$/t", label="Japan aluminium premium"),
    "LME_ZINC": dict(exchange="LME", root="ZS", basis="expiry", unit="$/t", label="Zinc"),
    "LME_LEAD": dict(exchange="LME", root="PB", basis="expiry", unit="$/t", label="Lead"),
    "LME_NICKEL": dict(exchange="LME", root="NI", basis="expiry", unit="$/t", label="Nickel"),
    "LME_TIN": dict(exchange="LME", root="SN", basis="expiry", unit="$/t", label="Tin"),
    "LME_COBALT": dict(exchange="LME", root="CO", basis="month", unit="$/t", label="Cobalt"),
    "LME_LITHIUM": dict(exchange="LME", root="LH", basis="month", unit="$/t", label="Lithium hydroxide"),
    "VLSFO_SG": dict(exchange="NYMEX", root="S5F", basis="month", unit="$/t", label="Ship fuel, Singapore", follows="BRENT"),
    "VLSFO_RDM": dict(exchange="NYMEX", root="R5F", basis="month", unit="$/t", label="Ship fuel, Rotterdam", follows="BRENT"),
    "EUA": dict(exchange="ICEENDEX", root="ECF", basis="expiry", unit="€/t", label="EU carbon"),
    "TC20": dict(exchange="NYMEX", root="TF2", basis="month", unit="$/t", label="Tanker, Gulf to Europe"),
    "FBX": dict(exchange="NYMEX", root="CS1", basis="month", unit="$/box", label="Containers, China to US West Coast"),
    "FBX_BACK": dict(exchange="NYMEX", root="CS5", basis="month", unit="$/box", label="Containers, Europe to Asia"),
}
DEPTH = 7                 # contracts kept on a curve
SETTLED_DAYS = 75         # an expired contract still prices the cargoes of its month
LEFT_END_DAYS = 7         # an expired future still anchors its curve this long


# ---- one contract at its last settlement

def session(bar_time):
    """Trade date of a daily bar. CME and SGX open a day's session the evening before."""
    if not bar_time:
        return None
    return (datetime.fromtimestamp(bar_time, timezone.utc) + timedelta(hours=13)).date().isoformat()


def settlement(today, close, previous=None, bar_time=None, before=None, previous_time=None):
    """(price, trade date, change that day) at the last settlement.

    The close is a live price while a session is open, and each contract trades at its own pace. A contract
    already trading today steps back one bar, so every price sits on a finished session.
    """
    day = session(bar_time)
    if day is None:
        return close, None, None
    if day >= today and previous is not None:
        return previous, session(previous_time), None if before is None else previous - before
    return close, day, None if previous is None else close - previous


def scan(body, market="futures", post=requests.post):
    r = post(SCAN.format(market), json=body, timeout=20, headers=AGENT)
    r.raise_for_status()
    return r.json().get("data", [])


# ---- the board

QUOTE = ["name", "close", "close[1]", "time", "close[2]", "time[1]", "Perf.W", "Perf.1M", "Perf.Y",
         "price_52_week_high", "price_52_week_low"]


def change(price, live, perf):
    """The feed's change in %, moved from its live price to the settlement."""
    return None if perf is None or perf <= -100 else round((price / (live / (1 + perf / 100)) - 1) * 100, 1)


def quote(row, today):
    """One line of the board. The changes are put on the settlement, since the feed counts them from its live price."""
    d = dict(zip(QUOTE, row["d"]))
    if d["close"] is None:
        return None
    price, day, move = settlement(today, d["close"], d["close[1]"], d["time"], d["close[2]"], d["time[1]"])
    low, high = d["price_52_week_low"], d["price_52_week_high"]
    return dict(v=price, d=day, day=None if move is None or price == move else round(move / (price - move) * 100, 1),
                w=change(price, d["close"], d["Perf.W"]), m=change(price, d["close"], d["Perf.1M"]), y=change(price, d["close"], d["Perf.Y"]),
                lo=None if low is None else min(low, price), hi=None if high is None else max(high, price))


def fetch_board(today, post=requests.post):
    """{family: [row]}, one row a price. A price the feed does not send is left out."""
    symbols = [r[1] for rows in BOARD.values() for r in rows]
    try:
        got = {r["s"]: r for r in scan({"symbols": {"tickers": symbols}, "columns": QUOTE}, post=post)}
    except (requests.RequestException, ValueError) as exc:
        log.warning("board failed: %s", exc)
        got = {}
    out = {}
    for family, rows in BOARD.items():
        out[family] = []
        for key, symbol, name, unit, chain, market in rows:
            q = quote(got[symbol], today) if symbol in got else None
            if q:
                out[family].append(dict(k=key, n=name, u=unit, chain=chain, market=market, **q))
            else:
                log.warning("no price for %s", symbol)
    return out


def fetch_euro(today, post=requests.post):
    """Dollars for a euro."""
    try:
        row = scan({"symbols": {"tickers": ["FX:EURUSD"]}, "columns": ["close"]}, "forex", post)[0]
        return float(row["d"][0])
    except (requests.RequestException, ValueError, IndexError, TypeError) as exc:
        log.warning("euro failed: %s", exc)
        return None


# ---- forward curves

COLUMNS = ["name", "close", "expiration", "close[1]", "time", "close[2]", "time[1]", "Perf.W", "Perf.1M"]


def month_of(contract):
    """'BRNF2027' -> (2027, 1)."""
    return int(contract[-4:]), MONTHS.index(contract[-5]) + 1


def align(rows):
    """Bring the contracts that missed the last session up to it.

    A thin contract keeps the price of the last day it traded while its neighbours move on, which puts a false
    kink in the curve. It moves by the change of the nearest contract that did trade.
    """
    days = [r["day"] for r in rows if r["day"]]
    if not days:
        return rows
    last = max(days)
    fresh = [i for i, r in enumerate(rows) if r["day"] == last and r["move"] is not None]
    for i, r in enumerate(rows):
        if fresh and r["day"] and r["day"] < last:
            r["close"] += rows[min(fresh, key=lambda j: abs(j - i))]["move"]
    return rows


def read_curve(data, today):
    """Every contract the feed lists for one curve, nearest first."""
    rows = []
    for row in data:
        name, close, expiry, previous, bar, before, previous_bar, week, month = ((row.get("d") or []) + [None] * 9)[:9]
        if close is None or not expiry:
            continue
        expiry = str(expiry)
        price, day, move = settlement(today, close, previous, bar, before, previous_bar)
        rows.append(dict(contract=name, close=float(price), expiry=f"{expiry[:4]}-{expiry[4:6]}-{expiry[6:8]}", day=day, move=move,
                         w=change(price, close, week), m=change(price, close, month)))
    return align(sorted(rows, key=lambda r: r["expiry"]))


def follow(raw):
    """Move a thin curve that missed the last session by the change of the liquid curve it follows."""
    for key, rows in raw.items():
        lead = raw.get(CURVES[key].get("follows"))
        if not rows or not lead:
            continue
        ours, theirs = (max((r["day"] for r in x if r["day"]), default=None) for x in (rows, lead))
        front = next((r for r in lead if r["day"] == theirs and r["move"] is not None), None)
        if ours and front and ours < theirs and front["close"] != front["move"]:
            pct = front["move"] / (front["close"] - front["move"])
            for r in rows:
                r["close"] *= 1 + pct


def fetch_curves(today, post=requests.post):
    """{curve: contracts, the expired ones included}."""
    raw = {}
    for key, c in CURVES.items():
        body = {"filter": [{"left": "exchange", "operation": "equal", "right": c["exchange"]},
                           {"left": "name", "operation": "match", "right": f"^{c['root']}[{MONTHS}]\\d{{4}}$"}],
                "columns": COLUMNS, "sort": {"sortBy": "expiration", "sortOrder": "asc"}, "range": [0, DEPTH + 2]}
        try:
            raw[key] = read_curve(scan(body, post=post), today)
        except (requests.RequestException, ValueError) as exc:
            log.warning("curve %s failed: %s", key, exc)
    follow(raw)
    return {k: [dict(r, close=round(r["close"], 6)) for r in rows] for k, rows in raw.items() if rows}


def one_contract(board, curves):
    """Puts the changes of the day, the week and the month on the contract shown.

    The feed follows the nearest contract of each day. When a month ends it jumps to the next one, and the gap between
    the two reads as a move of the price. The change over a year stays between the nearest contracts of the two dates.
    """
    root = {(c["exchange"], c["root"]): key for key, c in CURVES.items()}
    symbol = {key: s for rows in BOARD.values() for key, s, *_ in rows}
    for rows in board.values():
        for r in rows:
            exchange, name = symbol[r["k"]].removesuffix("1!").split(":")
            mine = curves.get(root.get((exchange, name))) or []
            c = next((c for c in mine if c.get("move") is not None and c["day"] == r["d"] and abs(c["close"] - r["v"]) < 1e-6 * max(1, abs(r["v"]))), None)
            if c and c["close"] != c["move"]:
                r["day"] = round(c["move"] / (c["close"] - c["move"]) * 100, 1) + 0.0
                r["w"], r["m"] = (r[k] if c.get(k) is None else c[k] for k in ("w", "m"))
    return board


def with_settled(curves, path, today):
    """Curves plus the last price of the contracts that stopped trading not long ago.

    A December gas contract expires in late November, yet a cargo delivered in December is still priced on it. The
    feed drops a contract soon after it expires, so each run writes the prices it saw to a small file.
    """
    path = Path(path)
    seen = {}
    if path.exists():
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row["curve"] in CURVES:
                    seen.setdefault(row["curve"], {})[row["contract"]] = dict(contract=row["contract"], close=float(row["close"]), expiry=row["expiry"])
    floor = (today - timedelta(days=SETTLED_DAYS)).isoformat()
    out = {}
    for key in CURVES:
        known = dict(seen.get(key, {}))
        known.update({c["contract"]: c for c in curves.get(key, [])})
        rows = sorted((c for c in known.values() if c["expiry"] >= floor), key=lambda c: c["expiry"])
        if rows:
            out[key] = rows
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["curve", "contract", "close", "expiry"])
        for key in sorted(out):
            w.writerows([key, c["contract"], c["close"], c["expiry"]] for c in out[key])
    return out


class Market:
    """The curves of the day, read for any date ahead."""

    def __init__(self, curves, today, euro=None):
        self.curves, self.today, self.euro = curves, today, euro

    def points(self, key):
        """(date, price) along a curve, nearest first. The last contract behind today stays as the left end."""
        rows = sorted(self.curves.get(key) or [], key=lambda c: c["expiry"])
        if CURVES[key]["basis"] == "month":
            months = sorted({month_of(c["contract"]): c["close"] for c in rows}.items())
            ahead = [i for i, (m, _) in enumerate(months) if m >= (self.today.year, self.today.month)]
            return [(date(y, m, 15), price) for (y, m), price in months[max(ahead[0] - 1, 0) if ahead else len(months):]]
        today, recent = self.today.isoformat(), (self.today - timedelta(days=LEFT_END_DAYS)).isoformat()
        past = [c for c in rows if recent <= c["expiry"] < today][-1:]
        return [(date.fromisoformat(c["expiry"]), c["close"]) for c in past + [c for c in rows if c["expiry"] >= today]]

    def at(self, key, days=0):
        """Price for a cargo `days` from today. The days between two contracts are interpolated, so nothing steps when one expires."""
        points = self.points(key)
        if not points:
            return None
        target = self.today + timedelta(days=round(days))
        if target <= points[0][0]:
            return points[0][1]
        for (d0, p0), (d1, p1) in zip(points, points[1:]):
            if target <= d1:
                return p0 + (p1 - p0) * (target - d0).days / max((d1 - d0).days, 1)
        return points[-1][1]

    def day(self, key):
        """Last session of a curve."""
        return max((c["day"] for c in self.curves.get(key) or [] if c.get("day")), default=self.today.isoformat())

    def usd(self, value):
        return None if value is None or self.euro is None else value * self.euro

    def strip(self, key, n=6):
        """[month, price] of the next contracts, for a chart."""
        first = (self.today.year, self.today.month)
        rows = [(month_of(c["contract"]), c["close"]) for c in self.curves.get(key) or [] if c["expiry"] >= self.today.isoformat() or CURVES[key]["basis"] == "month"]
        return [["%04d-%02d" % m, round(v, 4)] for m, v in sorted(rows) if m >= first][:n]
