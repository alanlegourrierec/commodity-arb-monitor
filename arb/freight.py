"""Freight rates of the day, from sources anyone can read.

Two listed funds hold freight futures and publish what they hold every day, with the price of each contract. BDRY holds
Capesize, Panamax and Supramax futures in dollars a day. BWET holds the VLCC route from the Gulf to China (TD3C) and the
Suezmax route from West Africa to Europe (TD20) in dollars a tonne. The product tanker and container rates are CME futures.
"""

import csv
import json
import logging
import re
from datetime import date, timedelta
from pathlib import Path

import requests

from .prices import CURVES

log = logging.getLogger(__name__)

FEED = "https://firestore.googleapis.com/v1/projects/amplify-etfs-data-feed/databases/(default)/documents/funds/{}/holdings"
FUNDS = {"BDRY": "https://amplifyetfs.com/bdry/", "BWET": "https://amplifyetfs.com/bwet/"}
RATES = {                  # key: (name, route, unit, how the fund names the contract)
    "cape": ("Capesize", "World average", "$/day", r"^Capesize 5TC"),
    "pmx": ("Panamax", "World average", "$/day", r"^Panamax"),
    "smx": ("Supramax", "World average", "$/day", r"^Supramax"),
    "td3c": ("VLCC", "Gulf to China", "$/t", r"^TD3C"),
    "td20": ("Suezmax", "West Africa to Europe", "$/t", r"^TD20"),
}
CME = {                    # key: (name, route, unit, curve of prices.py)
    "tc20": ("LR2 product tanker", "Gulf to Europe", "$/t", "TC20"),
    "fbx": ("Container ship", "China to US West Coast", "$/box", "FBX"),
    "back": ("Container ship", "Europe to Asia", "$/box", "FBX_BACK"),
}
MONTH = re.compile(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w* (\d\d)$")
NAMES = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
KEEP_DAYS = 400            # rows kept in data/freight.csv
FIELDS = ["date", "key", "month", "value"]


# ---- the funds

def _plain(value):
    """A field of the feed, which wraps every value in its type."""
    kind, v = next(iter(value.items()))
    return float(v) if kind in ("doubleValue", "integerValue") else v


def read_holdings(document):
    """(date, {(key, month): price}) of one day of one fund."""
    fields = document["fields"]
    out = {}
    for item in fields["holdings"]["arrayValue"].get("values", []):
        h = {k: _plain(v) for k, v in item["mapValue"]["fields"].items() if k in ("SecurityName", "Price")}
        month = MONTH.search(str(h.get("SecurityName", "")))
        key = next((k for k, (_, _, _, rx) in RATES.items() if re.search(rx, str(h.get("SecurityName", "")))), None)
        if key and month and isinstance(h.get("Price"), float) and h["Price"] > 0:
            out[key, "20%s-%02d" % (month[2], NAMES.index(month[1]) + 1)] = h["Price"]
    return _plain(fields["asOfDate"])[:10], out


def fetch_fund(fund, day=None, get=requests.get):
    """What the fund held on its last day, or on `day`."""
    url = FEED.format(fund)
    r = get(f"{url}/{day}", timeout=20) if day else get(url, params={"pageSize": 1, "orderBy": "__name__ desc"}, timeout=20)
    if day and r.status_code == 404:
        return None                                        # not a trading day
    r.raise_for_status()
    document = r.json() if day else r.json()["documents"][0]
    return read_holdings(document)


# ---- the file that keeps one line a contract and a day

def load(path):
    path = Path(path)
    if not path.exists():
        return {}
    with open(path, newline="", encoding="utf-8") as f:
        return {(r["date"], r["key"], r["month"]): float(r["value"]) for r in csv.DictReader(f)}


def save(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        w.writerows([*k, f"{v:g}"] for k, v in sorted(rows.items()))


def update(path, market, today, get=requests.get):
    """Read the funds and the CME curves, add the day to the file, and return the whole file.

    The first run also reads the funds a week and a month back, so that a change can be shown at once. A fund that does
    not answer leaves its last day in place, and the page shows that date.
    """
    rows = load(path)
    for fund in FUNDS:
        try:
            day, prices = fetch_fund(fund, get=get)
            rows.update({(day, key, month): v for (key, month), v in prices.items()})
            for back in (7, 30):
                if any(d < day and k in {k for k, _ in prices} for d, k, _ in rows if d <= (date.fromisoformat(day) - timedelta(days=back)).isoformat()):
                    continue
                for shift in range(4):                     # a day off is skipped
                    old = fetch_fund(fund, (date.fromisoformat(day) - timedelta(days=back + shift)).isoformat(), get)
                    if old:
                        rows.update({(old[0], key, month): v for (key, month), v in old[1].items()})
                        break
        except (requests.RequestException, KeyError, IndexError, ValueError, StopIteration) as exc:
            log.warning("fund %s failed, its last day is kept: %s", fund, exc)
    for key, (_, _, _, curve) in CME.items():
        for month, v in market.strip(curve, 4):
            rows[market.day(curve), key, month] = v
    oldest = (today - timedelta(days=KEEP_DAYS)).isoformat()
    rows = {k: v for k, v in rows.items() if k[0] >= oldest}
    save(path, rows)
    return rows


# ---- what the site shows

def summary(rows, today):
    """{key: last day, nearest months, change of the same contract over a week and a month}."""
    out = {}
    for key, (name, route, unit, *_) in {**RATES, **CME}.items():
        mine = {(d, m): v for (d, k, m), v in rows.items() if k == key}
        if not mine:
            continue
        last = max(d for d, _ in mine)
        seen = min(last, today.isoformat())                # the funds put the next working day on their list, and a price of tomorrow would look odd
        first = today.strftime("%Y-%m")
        months = sorted(m for d, m in mine if d == last and m >= first) or sorted(m for d, m in mine if d == last)
        near = months[0]

        def before(days):
            limit = (date.fromisoformat(last) - timedelta(days=days)).isoformat()
            past = [d for d, m in mine if m == near and d <= limit]
            return None if not past else round((mine[last, near] / mine[max(past), near] - 1) * 100, 1)

        fund = "BDRY" if unit == "$/day" else "BWET"
        src = ["CME, by way of TradingView", seen, "https://www.tradingview.com/symbols/NYMEX-%s1%%21/" % CURVES[CME[key][3]]["root"]] if key in CME \
            else [f"Amplify, holdings of the fund {fund}", seen, FUNDS[fund]]
        out[key] = dict(n=name, r=route, u=unit, v=mine[last, near], m=near, d=seen, next=[[m, mine[last, m]] for m in months[:3]],
                        w=before(6), mo=before(28), src=src)
    return out


def fetch_funds_history(get_history=None):
    """One year of closes of the two funds, for the chart of the page."""
    if get_history is None:
        import yfinance as yf

        def get_history(ticker):
            close = yf.Ticker(ticker).history(period="1y", interval="1d")["Close"].dropna()
            return [[d.strftime("%Y-%m-%d"), round(float(v), 2)] for d, v in close.items()]
    out = {}
    for fund in FUNDS:
        try:
            rows = get_history(fund)
            if len(rows) > 20:
                out[fund] = rows[::2] + ([rows[-1]] if len(rows) % 2 == 0 else [])      # every other day is enough for a line
        except Exception as exc:                           # network errors and rate limits
            log.warning("Yahoo %s failed: %s", fund, exc)
    return out


def with_last(history, path):
    """Keep the last chart when Yahoo does not answer."""
    path = Path(path)
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    out = {f: history.get(f) or old.get(f) for f in FUNDS if history.get(f) or old.get(f)}
    if history:
        path.write_text(json.dumps(out, separators=(",", ":")) + "\n", encoding="utf-8")
    return out


# ---- the voyage model, with the ships of the map

class Ships:
    """Prices a voyage with the freight and the fuel of the day. The figures of each ship are those of the map."""

    def __init__(self, file, rates, market):
        data = json.loads(Path(file).read_text(encoding="utf-8"))
        self.ship, self.bench, self.handy = data["ship"], data["bench"], data["handy"]
        self.margin, self.fee = data["margin"], data["fee"]     # time lost to weather at sea, commission of the brokers
        self.rates, self.market = rates, market

    def fuel(self, hub, days=30):
        return self.market.at("VLSFO_RDM" if hub == "rt" else "VLSFO_SG", days)

    def rate(self, key, month):
        """The contract of the month the cargo loads, or the nearest one."""
        r = self.rates.get(key)
        if not r:
            return None
        return min(r["next"], key=lambda x: abs((int(x[0][:4]) - month[0]) * 12 + int(x[0][5:]) - month[1]))[1]

    def hire(self, key, month, ahead=30):
        """Dollars a day. A tanker rate in dollars a tonne is turned into a hire with the voyage it is quoted for."""
        if key == "hdy":
            v = self.rate("smx", month)
            return None if v is None else v * self.handy
        v, b = self.rate(key, month), self.bench.get(key)
        if v is None or not b:
            return v
        s, fuel = self.ship[b["m"]], self.fuel(b["f"], ahead)
        sea = b["nm"] / s["kn"] / 12 * self.margin
        paid = v * b["cargo"] * (1 - self.fee) - s["cost"] - b.get("canal", 0)
        return None if fuel is None else max(0.0, (paid - sea * s["fuel"] * fuel) / (sea + s["port"]))

    def voyage(self, model, nm, cargo, hire, hub="sg", canal=0.0, carbon=False, ahead=30):
        """Cost of a tonne carried, the days paid and the days at sea with the cargo. Large ships pay the way back empty."""
        s, fuel = self.ship[model], self.fuel(hub, ahead)
        laden = nm / s["kn"] / 24 * self.margin
        sea = laden if s.get("ow") else 2 * laden
        burnt = sea * s["fuel"]
        fixed = burnt * fuel + s["cost"] + canal
        ets = 0.0
        if carbon and self.market.at("EUA", 30) is not None:   # half of the emissions of a voyage into or out of Europe
            ets = burnt * 3.114 * .5 * (self.market.usd(self.market.at("EUA", 30)) or 0)
        days = sea + s["port"]
        return dict(per_t=None if hire is None else (hire * days + fixed) / (1 - self.fee) / cargo, ets=ets / cargo, days=days, laden=laden, fixed=fixed + ets, cargo=cargo)
