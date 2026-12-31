"""Supply and demand. The texts are typed by hand, so the tests check that they can be trusted and shown."""

import json
import re
from datetime import date

import pytest

from arb import balance, news, prices, stocks
from run import DATA, WEB
from tests import fakes

NOTES = balance.load(DATA / "balance.json")
MARKETS = NOTES["markets"]
TODAY = date.fromisoformat(fakes.MARKET["day"])
DATED = re.compile(r", (?:\d{1,2} )?[A-Z][a-z]{2} 20\d\d$")


def test_twenty_markets_in_four_groups():
    assert [m["id"] for m in MARKETS] and {m["id"] for m in MARKETS} == set(news.MARKETS)
    assert list(dict.fromkeys(m["group"] for m in MARKETS)) == ["Energy", "Ferrous", "Non-ferrous", "Ships"]
    assert date.fromisoformat(NOTES["written"])


@pytest.mark.parametrize("m", MARKETS, ids=lambda m: m["id"])
def test_a_market_says_its_state_and_why(m):
    assert m["tone"] in ("tight", "mixed", "long") and 0 < len(m["state"]) <= 24 and len(m["read"]) <= 420
    assert (WEB / "data" / f"{m['chain']}.json").exists() and m["chain"] == news.CHAINS[m["id"]]
    for part in ("supply", "demand", "stocks"):
        if m[part] is not None:                                        # null when nobody counts it for free
            assert m[part][0] in (-1, 0, 1) and 0 < len(m[part][1]) <= 60, (m["id"], part)
    assert m["supply"] and set(m["facts"]) <= {"Supply", "Demand", "Stocks", "Rates", "Scrap", "Watch"}
    for facts in m["facts"].values():
        for f in facts:
            assert f["url"].startswith("https://") and DATED.search(f["source"]) and len(f["text"]) <= 330, f["text"]
    assert set(m.get("curves", [])) <= set(prices.CURVES)
    assert set(m.get("weekly", [])) <= set(stocks.SERIES) | {"gas_storage"}


def test_the_texts_keep_to_plain_punctuation():
    for m in MARKETS:
        texts = [m["name"], m["state"], m["read"], m.get("flows_note", "")] + [m[p][1] for p in ("supply", "demand", "stocks") if m[p]] + [f["text"] for l in m["facts"].values() for f in l]
        for text in texts:
            assert not re.search(r"[;—–]", text) and ":" not in re.sub(r"\d{1,2}:\d{2}", "", text), text


def curve(*prices_):
    months = "FGHJKM"
    return prices.Market({"NEWC": [dict(contract=f"NCF{months[i]}2027", close=p, expiry=f"2027-0{i + 1}-28") for i, p in enumerate(prices_)]}, TODAY)


def test_a_curve_that_falls_is_the_sign_of_a_short_market():
    assert balance.curve(curve(100, 98, 96, 94, 92), "NEWC")["push"] == 1
    assert balance.curve(curve(100, 102, 104, 106, 108), "NEWC")["push"] == -1
    flat = balance.curve(curve(100, 100, 100, 100, 99.99), "NEWC")
    assert flat["push"] == 0 and json.dumps(flat["pct"]) == "0.0"       # never minus zero
    assert balance.curve(curve(100), "NEWC") is None
