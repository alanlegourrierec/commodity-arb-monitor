"""The arbitrages of the site.

A cargo bought today loads in about a month and lands a voyage later. The purchase is priced for the day it loads and the
sale for the day it lands, both read off the forward curve. What is left is the sale less the purchase, the ship and every
other cost the seller pays. A trade is open when enough is left, and close to open when the gap is small.

Two kinds of trade are shown. For the first, every number is automatic. For the second no free rate exists for the ship,
so the site gives what the ship may cost before the trade stops paying.
"""

import csv
from datetime import timedelta
from pathlib import Path

from .french import say

LOAD = 30                  # days between the deal and the loading
MONEY = .05                # cost of money, a year
INSURANCE = .0005          # of the value of the cargo
BBL = {"wti": 7.6, "murban": 7.6}      # barrels in a tonne
LB = 2204.62               # pounds in a tonne
SHORT_TON = 1.10231        # short tons in a tonne
MWH = .29307               # MWh in a million BTU
NEAR = .03                 # a trade is close to open when it misses by less than this share of the sale

# Rules that change on 1 January. The one of the year the cargo lands applies.
US_COPPER = {2026: 0.0, 2027: .15, 2028: .30}
CBAM_MARKUP = {2026: .10, 2027: .20, 2028: .30}
CBAM_FACTOR = {2026: .975, 2027: .95, 2028: .90, 2029: .775, 2030: .515}

# The costs that no market gives. They are the same every day and the page lists them.
ASSUMED = {
    "coal_loss": (.003, "Coal lost on the way and in the ports, share of the cargo"),
    "coal_misc": (.5, "Coal inspection and agency, $ a tonne"),
    "coal_japan": (5.0, "Discount of South African coal in Japan, $ a tonne"),
    "crude_dock": (.35, "Terminal fees to load crude in Houston, $ a barrel"),
    "crude_misc": (.05, "Crude inspection and agency, $ a barrel"),
    "crude_loss": (.002, "Crude lost on the way, share of the cargo"),
    "loadout": (50.0, "Taking copper or aluminium out of an LME warehouse, $ a tonne"),
    "box": (26.0, "Tonnes of aluminium in a 40 foot container"),
    "alu_inland": (110.0, "Aluminium from a US port to the Midwest by truck or barge, the 5 cents a pound that the trade press counts, $ a tonne"),
    "coil_port": (30.0, "Steel coil from a mill in the Ruhr to a ship in Antwerp, $ a tonne"),
    "coil_discount": (70.0, "What an imported coil gives up against a US coil, port costs included, $ a tonne"),
    "lng_fee": (2.5, "Fee paid to liquefy the gas in the US, $ per MMBtu"),
    "lng_gas": (1.15, "Gas bought for a tonne of LNG, times the Henry Hub price"),
    "lng_regas": (.4, "Landing LNG and sending the gas out in Europe, $ per MMBtu"),
    "lng_boil": (.001, "LNG that boils off, share of the cargo a day"),
}
A = {k: v[0] for k, v in ASSUMED.items()}
RULES = [
    ("US tariff on refined copper, 15% in 2027 and 30% from 2028", "White House, proclamation of 30 December 2026", "https://www.whitehouse.gov/presidential-actions/2026/12/further-strengthening-actions-taken-to-adjust-imports-of-copper-into-the-united-states/"),
    ("US tariff on aluminium and steel, 50% of the full value", "Federal Register, Proclamation 11021 of 2 April 2026", "https://www.federalregister.gov/documents/full_text/html/2026/04/09/2026-06960.html"),
    ("EU duties on Chinese coil, 35.9% for most mills", "EUR-Lex, Regulations (EU) 2023/1122 and 2023/1123", "https://eur-lex.europa.eu/eli/reg_impl/2023/1122/oj/eng"),
    ("EU duty on steel above the quota, 50%", "EUR-Lex, Regulation (EU) 2026/1384", "https://eur-lex.europa.eu/eli/reg/2026/1384/oj"),
    ("EU carbon border charge, default values for Chinese coil", "EUR-Lex, Regulation (EU) 2025/2621", "https://eur-lex.europa.eu/eli/reg_impl/2025/2621/oj"),
]


MONTHS = ("January February March April May June July August September October November December".split(),
          "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split())


def paid(ship):
    """The cost of a ship that US customs have seen, with the months it was paid in."""
    (y, m), (z, n) = (x.split("-") for x in (ship["m"][0], ship["m"][-1]))
    (en, fr), (en2, fr2) = ([names[int(x) - 1] for names in MONTHS] for x in (m, n))
    if (y, m) == (z, n):
        when = f"in {en2} {z}", f"en {fr2} {z}"
    else:
        when = f"from {en}{'' if y == z else ' ' + y} to {en2} {z}", f"{'d’' if fr[0] in 'ao' else 'de '}{fr}{'' if y == z else ' ' + y} à {fr2} {z}"
    return say(f"Ship and insurance, as paid {when[0]}", f"Navire et assurance, prix payé {when[1]}"), ship["v"], "ship"


def of_year(table, year):
    return table[min(max(year, min(table)), max(table))]


class Desk:
    """Everything a trade needs, with the dates of its cargo."""

    def __init__(self, market, ships, paid=None):
        self.m, self.ships, self.paid = market, ships, paid or {}
        self.month = (market.today + timedelta(days=LOAD)).timetuple()[:2]

    def sea(self, model, nm, cargo, key, hub="sg", **more):
        return self.ships.voyage(model, nm, cargo, self.ships.hire(key, self.month), hub, **more)

    def day(self, days):
        return (self.m.today + timedelta(days=round(days))).isoformat()

    def year(self, days):
        return (self.m.today + timedelta(days=round(days))).year

    def money(self, value, days):
        return value * MONEY * days / 360


def trade(desk, id, chain, name, frm, to, unit, ship, days, buy, costs, sell, route=None, note=None):
    """One row of the page. A price that is missing leaves the trade out."""
    if buy[1] is None or sell[1] is None or any(c[1] is None for c in costs):
        return None
    costs = [[n, round(v, 3), kind] for n, v, kind in costs if abs(v) > 1e-9]
    left = sell[1] - buy[1] - sum(c[1] for c in costs)
    share = left / sell[1]
    state = "open" if left > 0 else "near" if share > -NEAR else "shut"
    return dict(id=id, chain=chain, n=name, frm=frm, to=to, u=unit, ship=ship, days=round(days), load=desk.day(LOAD), land=desk.day(LOAD + days),
                buy=[buy[0], round(buy[1], 3)], costs=costs, sell=[sell[0], round(sell[1], 3)], left=round(left, 3), pct=round(share * 100, 1), state=state,
                **({"route": route} if route else {}), **({"note": note} if note else {}))


# ---- coal

def coal_europe(d):
    v = d.sea("cape", 7136, 150_000, "cape", "rt", carbon=True)
    if v["per_t"] is None:
        return None
    fob = d.m.at("API4", LOAD)
    return trade(d, "coal-za-eu", "coal", "Coal", "South Africa", "Europe", "$/t", "Capesize, 150,000 t", v["laden"], ("Loaded in Richards Bay", fob),
                 [("Ship", v["per_t"], "ship"), ("EU carbon for the ship", v["ets"], "tax"), ("Losses, insurance, money and checks", other(d, fob, v["laden"], A["coal_loss"], A["coal_misc"]), "other")],
                 ("Delivered in Rotterdam", d.m.at("API2", LOAD + v["laden"])), "coal-c-za")


def coal_japan(d):
    v, rival = d.sea("cape", 7862, 150_000, "cape"), d.sea("pmx", 4356, 80_000, "pmx")
    if v["per_t"] is None or rival["per_t"] is None:
        return None
    fob, newc = d.m.at("API4", LOAD), d.m.at("NEWC", LOAD + v["laden"])
    return trade(d, "coal-za-jp", "coal", "Coal", "South Africa", "Japan", "$/t", "Capesize, 150,000 t", v["laden"], ("Loaded in Richards Bay", fob),
                 [("Ship", v["per_t"], "ship"), ("Losses, insurance, money and checks", other(d, fob, v["laden"], 0, A["coal_misc"]), "other")],
                 ("Price of Australian coal in Japan, less a discount", None if newc is None else newc + rival["per_t"] - A["coal_japan"]), "coal-s1-za-jp",
                 "Japan buys Australian coal. A South African cargo has to match its price landed in Japan and sells 5 $ a tonne lower, because Japanese boilers are made for Australian coal.")


def other(d, value, days, loss, misc):
    return None if value is None else value * (loss + INSURANCE) + d.money(value, days + 3) + misc


# ---- crude

def crude_europe(d):
    v = d.sea("szmx", 5015, 145_000, "td20", "rt", carbon=True)
    if v["per_t"] is None:
        return None
    wti, k = d.m.at("WTI_HOUSTON", LOAD), BBL["wti"]
    dated = d.m.at("DATED_BRENT", LOAD + v["laden"]) or d.m.at("BRENT", LOAD + v["laden"])
    return trade(d, "crude-us-eu", "oil", "Crude oil", "United States", "Europe", "$/bbl", "Suezmax, 1 million barrels", v["laden"], ("WTI in Houston", wti),
                 [("Ship", v["per_t"] / k, "ship"), ("EU carbon for the ship", v["ets"] / k, "tax"), ("Terminal, insurance and money", crude_other(d, wti, v["laden"]), "other")],
                 ("Dated Brent", dated), "oil-s1-us-nl", "The hire of the Suezmax is worked out from the West Africa to Europe rate of the day.")


def crude_other(d, value, days, loss=0.0):
    return None if value is None else A["crude_dock"] + A["crude_misc"] + value * (loss + INSURANCE) + d.money(value, days + 2.5)


# ---- copper and aluminium

def copper_us(d):
    days, buy, sell, ship = 14, d.m.at("LME_COPPER", LOAD), d.m.at("COMEX_COPPER", LOAD + 14), d.paid.get("copper")
    if buy is None or not ship:
        return None
    rate = of_year(US_COPPER, d.year(LOAD + days))
    return trade(d, "copper-eu-us", "copper", "Copper", "Rotterdam", "United States", "$/t", "Containers or a small ship", days, ("Copper in London", buy),
                 [paid(ship), (f"US tariff, {rate:.0%}", rate * buy, "tax"), ("Warehouse and money", A["loadout"] + d.money(buy, days), "other")],
                 ("Copper in New York", None if sell is None else sell * LB), "copper-c-us")


def alu_us(d):
    days, buy, prem, ship = 14, d.m.at("LME_ALU", LOAD), d.m.at("ALU_DUP_RDM", LOAD), d.paid.get("copper")
    land, extra = d.m.at("LME_ALU", LOAD + days), d.m.at("MIDWEST_PREMIUM", LOAD + days)
    if buy is None or prem is None or not ship:
        return None
    return trade(d, "alu-eu-us", "aluminium", "Aluminium", "Rotterdam", "United States", "$/t", "Containers or a small ship", days, ("London price and Rotterdam premium", buy + prem),
                 [paid(ship), ("From the port to the Midwest", A["alu_inland"], "ship"), ("US tariff, 50%", .5 * (buy + prem), "tax"), ("Warehouse and money", A["loadout"] + d.money(buy, days), "other")],
                 ("London price and US Midwest premium", None if land is None or extra is None else land + extra * LB), "aluminium-c-us",
                 "Hardly any European aluminium goes to the US under this duty, so customs give no price for its ship. It is the one of copper, which fills the same container with the same weight.")


def alu_japan(d, half=False):
    """Paid at the container future from Europe to Asia. Without it the trade goes to the table of those that have no free rate."""
    days, buy, prem, box = 45, d.m.at("LME_ALU", LOAD), d.m.at("ALU_DUP_RDM", LOAD), d.m.at("FBX_BACK", LOAD)
    land, extra = d.m.at("LME_ALU", LOAD + days), d.m.at("JAPAN_PREMIUM", LOAD + days)
    if None in (buy, prem, land, extra) or half != (box is None):
        return None
    other = A["loadout"] + buy * INSURANCE + d.money(buy, days)
    if half:
        left = land + extra - buy - prem - other
        return ceiling("alu-eu-jp", "aluminium", "Aluminium", "Rotterdam", "Japan", "Container ship", days, "$/t", left, None, "aluminium-c-jp", "Paid by the tonne and not by the day.")
    return trade(d, "alu-eu-jp", "aluminium", "Aluminium", "Rotterdam", "Japan", "$/t", "Container ship", days, ("London price and Rotterdam premium", buy + prem),
                 [("Container from Europe to Asia", box / A["box"], "ship"), ("Warehouse, insurance and money", other, "other")], ("London price and Japan premium", land + extra), "aluminium-c-jp",
                 "Ships go back to Asia half empty, so a container costs far less this way than the other.")


# ---- steel coil

def coil_us(d):
    days, mill, us, ship = 18, d.m.at("HRC_NWE", LOAD), d.m.at("HRC_US", LOAD + 18), d.paid.get("coil")
    if mill is None or not ship:
        return None
    fob = mill + A["coil_port"]
    return trade(d, "steel-eu-us", "steel", "Steel coil", "Europe", "United States", "$/t", "Small ship, coils in the hold", days, ("Coil at a mill in the Ruhr", mill),
                 [("From the mill to Antwerp", A["coil_port"], "ship"), paid(ship), ("US tariff, 50%", .5 * fob, "tax"), ("Discount of an import and money", A["coil_discount"] + d.money(fob, days), "other")],
                 ("Coil in the US Midwest", None if us is None else us * SHORT_TON), "steel-c-us")


def cbam(d, days):
    """EU carbon certificates for a tonne of Chinese coil, in dollars. Default emissions, less what European mills still get free."""
    eua = d.m.usd(d.m.at("EUA", LOAD))
    year = d.year(days)
    return None if eua is None else max(0.0, 3.187 * (1 + of_year(CBAM_MARKUP, year)) - of_year(CBAM_FACTOR, year) * 1.370) * eua


def coil_europe(d):
    """A Supramax at the rate of the day, round the Cape. On 10 and 17 March 2026 the same sum gave 52 and 53 dollars to Turkey, when traders paid 50 to 55 and 55."""
    v, fob = d.sea("smx", 14449, 45_000, "smx", carbon=True), d.m.at("HRC_CHINA", LOAD)
    if fob is None or v["per_t"] is None:
        return None
    cif, eu = fob + v["per_t"] + fob * INSURANCE, d.m.at("HRC_NWE", LOAD + v["laden"])
    return trade(d, "steel-cn-eu", "steel", "Steel coil", "China", "Europe", "$/t", "Supramax, 45,000 t", v["laden"], ("Coil loaded in China", fob),
                 [("Ship", v["per_t"], "ship"), ("EU duties on Chinese coil, 35.9%", .359 * cif, "tax"), ("EU carbon border charge", cbam(d, LOAD + v["laden"]), "tax"), ("EU carbon for the ship", v["ets"], "tax"), ("Insurance and money", fob * INSURANCE + d.money(fob, v["laden"]), "other")],
                 ("Coil in northern Europe", eu), "steel-s3-cn-it",
                 say(f"Inside the EU quota. Outside it a duty of 50% adds {.5 * cif:.0f} $ a tonne.", f"Dans le quota de l’UE. Hors quota, un droit de 50\u00a0% ajoute {.5 * cif:.0f}\u00a0$ la tonne."))


# ---- trades where the ship has no free rate

def crude_asia(d):
    """WTI into China against Murban landed the same day. Both sail on a VLCC, so the longer trip decides."""
    long, short = d.sea("vlcc", 15041, 270_000, None), d.sea("vlcc", 5442, 270_000, None)
    k, wti = BBL["wti"], d.m.at("WTI_HOUSTON", LOAD)
    murban = d.m.at("MURBAN", LOAD + long["laden"] - short["laden"])
    if wti is None or murban is None:
        return None
    left = murban + short["fixed"] / 270_000 / BBL["murban"] - wti - long["fixed"] / 270_000 / k - crude_other(d, wti, long["laden"], A["crude_loss"])
    return ceiling("crude-us-cn", "oil", "Crude oil", "United States", "China", "VLCC", long["laden"], "$/bbl", left, left * 270_000 * k / (long["days"] - short["days"]), "oil-c-us",
                   "Against crude from Abu Dhabi that loads outside Hormuz. The US trip lasts longer, so a dear ship closes it.")


def lng(d, to):
    """US LNG, for a buyer who pays the liquefaction fee."""
    europe = to == "eu"
    nm, canal = (4974, 0) if europe else (9328, 2 * d.ships.ship["lng"]["panama"])      # the canal is paid both ways
    v = d.sea("lng", nm, 1.0, None, canal=canal, carbon=False)
    loaded = 174_000 * .985 * 22.6                         # MMBtu in a full ship
    hh = d.m.at("HENRY_HUB", LOAD)
    land = LOAD + v["laden"]
    sell = d.m.usd(d.m.at("TTF", land)) if europe else d.m.at("JKM", land)
    if hh is None or sell is None:
        return None
    sell = sell * MWH - A["lng_regas"] if europe else sell
    cost = A["lng_gas"] * hh + A["lng_fee"]
    lost = A["lng_boil"] * v["laden"]
    left = sell * (1 - lost) - cost - cost * INSURANCE - d.money(cost, v["laden"]) - v["fixed"] / loaded - lost * A["lng_gas"] * hh
    return ceiling("lng-us-eu" if europe else "lng-us-jp", "gas", "LNG", "United States", "Europe" if europe else "Japan, by Panama", "LNG carrier", v["laden"], "$/MMBtu", left, left * loaded / v["days"],
                   "gas-s1-us-nl" if europe else "gas-s1-us-jp", "For a buyer who has a contract to liquefy gas in the US.")


def ceiling(id, chain, name, frm, to, ship, days, unit, left, hire, route, note):
    return dict(id=id, chain=chain, n=name, frm=frm, to=to, ship=ship, days=round(days), u=unit, left=round(left, 2), state="shut" if left <= 0 else "ceiling", route=route, note=note,
                **({} if hire is None else {"hire": round(max(hire, 0), -2)}))


def evaluate(market, ships, paid=None):
    d = Desk(market, ships, paid)
    full = [coal_europe(d), coal_japan(d), crude_europe(d), copper_us(d), alu_us(d), alu_japan(d), coil_us(d), coil_europe(d)]
    half = [lng(d, "eu"), lng(d, "jp"), crude_asia(d), alu_japan(d, half=True)]
    order = {"open": 0, "near": 1, "shut": 2}
    return sorted((t for t in full if t), key=lambda t: (order[t["state"]], -t["pct"])), [t for t in half if t]


# ---- since when a trade is open

def remember(path, trades, day):
    """Adds the state of the day to the file and tells since when each open trade has been open."""
    path = Path(path)
    rows = []
    if path.exists():
        with open(path, newline="", encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f) if r["date"] != day]
    for t in trades:
        mine = sorted((r for r in rows if r["id"] == t["id"] and r["date"] < day), key=lambda r: r["date"], reverse=True)
        run = []
        for r in mine:
            if (r["state"] == "open") != (t["state"] == "open"):
                break
            run.append(r["date"])
        if len(run) < len(mine):                           # nothing is said when the file has never seen it change
            t["since"] = run[-1] if run else day
        if mine:
            t["was"] = float(mine[0]["left"])
    rows += [dict(date=day, id=t["id"], left=t["left"], state=t["state"]) for t in trades]
    rows.sort(key=lambda r: (r["date"], r["id"]))
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["date", "id", "left", "state"])
        w.writeheader()
        w.writerows(rows)
    return trades
