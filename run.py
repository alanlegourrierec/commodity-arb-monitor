"""Builds the site.

    python run.py                       reads every source and writes site/
    python run.py --offline             the same with the files of tests/fixtures, no network needed

The pages in web/ never change. Each run writes site/today.json, which holds every number of the day, site/fr.json, which
holds its French, and site/check.json, the list of what a person should read again. It keeps in data/ what the next run needs.
"""

import argparse
import hashlib
import json
import logging
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

import requests

from arb import alerts, balance, checks, customs, freight, french, news, ports, prices, stocks, trades

ROOT = Path(__file__).parent
DATA, WEB, OUT = ROOT / "data", ROOT / "web", ROOT / "site"

# Voyages of the freight page. Cargo, from, to, route of the map, price of the cargo and its units in a tonne. The ship, the
# miles and the cargo are those of the map. A voyage that the map does not price has its own (ship, miles, tonnes, rate, fuel port).
VOYAGES = [
    ("Iron ore", "Australia", "China", "steel-s1-au-cn", "ore", 1, None),
    ("Iron ore", "Tubarão in Brazil", "China", "steel-s1-br-cn", "ore", 1, ("cape", 11155, 170_000, "cape", "sg")),
    ("Bauxite", "Guinea", "China", "aluminium-s1-gn-cn", None, 1, None),
    ("Steam coal", "South Africa", "Europe", "coal-c-za", "api2", 1, ("cape", 7136, 150_000, "cape", "rt")),
    ("Steam coal", "Australia", "Japan", "coal-s1-au-jp", "newc", 1, None),
    ("Steam coal", "Indonesia", "India", "coal-s1-id-in", "newc", 1, None),
    ("Nickel ore", "Philippines", "China", "nickel-s1-ph-cn", None, 1, None),
    ("Crude oil", "Saudi Arabia", "China", "oil-s1-sa-cn", "brent", 7.33, None),
    ("Crude oil", "West Africa", "Europe", "oil-c-ng", "brent", 7.33, (None, 4440, 130_000, "td20", "rt")),
    ("Diesel", "Kuwait", "France", "oil-s3-kw-fr", "gasoil", 1, None),
]


def voyages(ships, rates, board, web=WEB):
    """What a tonne pays to sail today, and its share of the price of the cargo."""
    value = {r["k"]: r["v"] for rows in board.values() for r in rows}
    maps, out = {}, []
    for name, frm, to, route, price, unit, own in VOYAGES:
        canal = 0
        if own is None:
            chain, key = route.split("-", 1)
            if chain not in maps:
                maps[chain] = {r["id"]: r for r in json.loads((web / "data" / f"{chain}.json").read_text(encoding="utf-8"))["routes"]}
            r = maps[chain][key]
            if "suez" in (r.get("via2") or []):             # priced by the way its rate is quoted for
                canal = ships.bench.get(r["h"], {}).get("canal", 0)
            own = (r["m"], r["nm2"] if canal else r["nm"], r["cargo"], r["h"], r.get("f", "sg"))
        model, nm, cargo, key, hub = own
        rate = rates.get(key)
        if not rate:
            continue
        month = tuple(int(x) for x in rate["m"].split("-"))
        cost = rate["v"] if model is None else ships.voyage(model, nm, cargo, ships.hire(key, month, 15), hub, canal=canal, ahead=15)["per_t"]
        if cost is None:
            continue
        worth = value.get(price)
        out.append(dict(n=name, frm=frm, to=to, ship=rate["n"], nm=nm, v=round(cost, 1), pct=None if worth is None else round(cost / (worth * unit) * 100, 1), route=route, rate=key))
    return out


def build(today, out, scan=requests.post, funds=requests.get, feeds=requests.get, session=None, history=None, data=DATA, offline=False):
    day = today.isoformat()
    board = prices.fetch_board(day, scan)
    if sum(len(rows) for rows in board.values()) < 10:
        raise SystemExit("too few prices came back, so the last pages stay online")
    curves = prices.fetch_curves(day, scan)
    prices.one_contract(board, curves)
    market = prices.Market(prices.with_settled(curves, data / "settled.csv", today), today, prices.fetch_euro(day, scan))
    rates = freight.summary(freight.update(data / "freight.csv", market, today, funds), today)
    ships = freight.Ships(WEB / "data" / "market.json", rates, market)
    if offline:
        straits_file, flows_file = ports.load(data / "chokepoints.json"), ports.load(data / "port_flows.json")
        weeks, gas = stocks.load(data / "us_stocks.csv"), ports.load(data / "us_gas.json")
    else:
        straits_file, flows_file = ports.update_straits(data / "chokepoints.json", today, session), ports.update_flows(data / "port_flows.json", today, session)
        weeks, gas = stocks.update(data / "us_stocks.csv", data / "us_gas.json", session)
    straits, flows = ports.straits(straits_file), ports.flows(flows_file)
    kept = customs.load(data / "paid.json") if offline else customs.update(data / "paid.json", today)
    paid = {g: p for g in customs.GOODS if (p := customs.paid(kept, g, today))}
    full, half = trades.evaluate(market, ships, paid)
    feed = news.load_feed(data / "news_feed.json") if offline else news.update_feed(data / "news_feed.json", today, feeds)
    hazards, power = alerts.page(alerts.load(data / "alerts.json") if offline else alerts.update(data / "alerts.json", WEB / "data", today), WEB / "data", today)
    sessions = [r["d"] for rows in board.values() for r in rows if r["d"]]
    page = dict(
        day=day, built=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), session=max(sorted(set(sessions)), key=sessions.count),
        board=board,
        trades=trades.remember(data / "trades.csv", full, day), ceilings=half, paid=paid, assumed=[list(v) for v in trades.ASSUMED.values()], rules=[list(r) for r in trades.RULES],
        freight=dict(d=max((r["d"] for r in rates.values()), default=None), rates=rates, voyages=voyages(ships, rates, board),
                     fuel={hub: dict(v=round(ships.fuel(hub, 15), 1), d=market.day("VLSFO_RDM" if hub == "rt" else "VLSFO_SG")) for hub in ("sg", "rt") if ships.fuel(hub, 15)},
                     funds=freight.with_last(freight.fetch_funds_history(history), data / "funds.json")),
        straits=straits,
        balance=balance.assemble(balance.load(data / "balance.json"), market, flows, weeks, gas, straits),
        news=news.assemble(news.load_events(data / "news.json"), feed, today),
    )
    seen = checks.run(data.parent, today, ask=not offline)
    mark(page, seen)
    words, missing = french.of(page, json.loads((data / "fr.json").read_text(encoding="utf-8")) if (data / "fr.json").exists() else {})
    page.update(hazards=hazards, power=power)                  # already in both languages
    if missing:
        logging.warning("%d texts have no French yet and stay in English: %s", len(missing), missing[:5])
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(WEB, out)
    stamp(out)
    for name, what in (("today", page), ("fr", words), ("check", dict(seen, day=day, french=missing, leaders=power))):
        (out / f"{name}.json").write_text(json.dumps(what, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    return page


def stamp(out):
    """Puts one version on the programs, the styles and the data of the map, so that a browser never mixes old ones with new ones."""
    ours = sorted(p for p in out.rglob("*") if p.suffix in (".js", ".css", ".json"))
    version = hashlib.sha1(b"".join(p.read_bytes() for p in ours)).hexdigest()[:8]
    for path in out.glob("*.html"):
        text = re.sub(r'((?:src|href)="[\w-]+\.(?:js|css))"', rf'\g<1>?v={version}"', path.read_text(encoding="utf-8"))
        path.write_text(text.replace("<html ", f'<html data-v="{version}" ', 1), encoding="utf-8")


def mark(page, seen):
    """Writes on each fact how old it is when it is old, and gives the list of the links that are dead."""
    old = {(r["market"], r["text"]): r["days"] for r in seen["old"]}
    for m in page["balance"]["markets"]:
        for facts in m["facts"].values():
            for f in facts:
                if (m["id"], f["text"]) in old:
                    f["old"] = old[m["id"], f["text"]]
    page["gone"] = [r["url"] for r in seen["dead"]]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--offline", action="store_true", help="use the feeds saved in tests/fixtures")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    today = datetime.now(timezone.utc).date()
    if args.offline:
        from datetime import date

        from tests import fakes
        page = build(date.fromisoformat(fakes.MARKET["day"]), OUT, fakes.scanner, fakes.funds, history=fakes.history, offline=True)
    else:
        page = build(today, OUT)
    print(f"{page['day']}, prices of {page['session']}, {len(page['trades'])} trades, {len(page['freight']['rates'])} freight rates, {len(page['news']['heads'])} headlines, {len(page['news']['map'])} of them on the map")


if __name__ == "__main__":
    main()
