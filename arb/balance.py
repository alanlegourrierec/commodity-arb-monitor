"""Supply and demand, one line a market.

The short verdicts on supply, demand and stocks, and the dated facts behind them, are typed into data/balance.json with a
source on every fact. They stay as written until someone edits them. Everything else is measured and refreshed by the run,
the price curve, the ships that load in the ports known for the trade, the US weekly stocks and the traffic of the straits.
"""

import json
from datetime import timedelta
from pathlib import Path

from . import stocks
from .prices import CURVES

NEAR, FAR = 30, 120        # days ahead between which the curve is read
FLAT = .15                 # % a month under which a curve is called flat


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def curve(market, key):
    """What the price for later delivery says. Paying more for now than for later is the sign of a short market."""
    points = market.points(key)
    if len(points) < 2:
        return None
    start = market.today + timedelta(days=NEAR)
    days = (min(start + timedelta(days=FAR - NEAR), points[-1][0]) - start).days
    if days < 20:                              # the curve stops too early to say anything
        return None
    near, far = market.at(key, NEAR), market.at(key, NEAR + days)
    pct = (far - near) / near * 100 / days * 30
    return dict(k=key, n=CURVES[key]["label"], u=CURVES[key]["unit"], pct=round(pct, 1) + 0.0, push=0 if abs(pct) < FLAT else 1 if pct < 0 else -1,
                points=market.strip(key, 7))


def assemble(notes, market, flows, weeks, gas, straits):
    """Every market of the page, each with what is measured for it today. A source that is missing leaves its block out."""
    by_name = {s["n"]: s for s in straits}
    out = []
    for note in notes["markets"]:
        m = {k: note[k] for k in ("id", "group", "name", "chain", "state", "tone", "read", "supply", "demand", "stocks", "facts")}
        m["curves"] = [c for c in (curve(market, k) for k in note.get("curves", [])) if c]
        m["flows"] = [flows[k] for k in note.get("flows", []) if k in flows]
        m["note"] = note.get("flows_note", "")
        m["weekly"] = stocks.rows(weeks, gas, note.get("weekly", []))
        m["straits"] = [by_name[n] for n in note.get("straits", []) if n in by_name]
        out.append(m)
    return dict(written=notes["written"], markets=out)
