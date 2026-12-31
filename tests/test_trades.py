"""The arbitrages."""

import json
from datetime import date

import pytest

import run
from arb import freight, prices, trades
from tests import fakes

TODAY = date.fromisoformat(fakes.MARKET["day"])


@pytest.fixture(scope="module")
def desk(tmp_path_factory):
    market = prices.Market(prices.fetch_curves(TODAY.isoformat(), fakes.scanner), TODAY, 1.17)
    rates = freight.summary(freight.update(tmp_path_factory.mktemp("f") / "freight.csv", market, TODAY, fakes.funds), TODAY)
    return trades.Desk(market, freight.Ships(run.WEB / "data" / "market.json", rates, market))


@pytest.fixture(scope="module")
def page(desk):
    return trades.evaluate(desk.m, desk.ships)


def test_every_trade_adds_up(page):
    full, half = page
    assert len(full) == 8 and len(half) == 3
    for t in full:
        assert t["left"] == pytest.approx(t["sell"][1] - t["buy"][1] - sum(c[1] for c in t["costs"]), abs=.01), t["id"]
        assert t["state"] == ("open" if t["left"] > 0 else "near" if t["left"] / t["sell"][1] > -trades.NEAR else "shut")
        assert {c[2] for c in t["costs"]} <= {"ship", "tax", "other"} and t["load"] == "2027-01-30" < t["land"]
    assert [t["state"] for t in full] == sorted((t["state"] for t in full), key=["open", "near", "shut"].index)


def test_the_us_duty_falls_on_the_full_price(desk):
    alu = trades.alu(desk, "us")
    duty = next(c[1] for c in alu["costs"] if c[2] == "tax")
    assert duty == pytest.approx(.5 * alu["buy"][1], abs=.01)            # London price and premium, not the London price alone
    assert next(c for c in trades.copper_us(desk)["costs"] if c[2] == "tax")[0] == "US tariff, 15%"


def test_a_rule_takes_the_year_the_cargo_lands():
    assert [trades.of_year(trades.US_COPPER, y) for y in (2025, 2026, 2027, 2028, 2031)] == [0, 0, .15, .30, .30]


def test_a_missing_price_leaves_the_trade_out(desk):
    curves = {k: v for k, v in desk.m.curves.items() if k != "COMEX_COPPER"}
    full, _ = trades.evaluate(prices.Market(curves, TODAY, 1.17), desk.ships)
    assert len(full) == 7 and "copper-eu-us" not in {t["id"] for t in full}


def test_the_page_says_since_when_a_trade_is_open(tmp_path):
    path = tmp_path / "trades.csv"
    row = lambda state: [dict(id="x", left=1.0 if state == "open" else -9.0, state=state)]
    assert "since" not in trades.remember(path, row("open"), "2026-12-28")[0]          # nothing is known on the first day
    trades.remember(path, row("shut"), "2026-12-29")
    assert trades.remember(path, row("open"), "2026-12-30")[0]["since"] == "2026-12-30"
    again = trades.remember(path, row("open"), "2026-12-31")[0]
    assert again["since"] == "2026-12-30" and again["was"] == 1.0
    trades.remember(path, row("open"), "2026-12-31")                                   # a second run on the same day changes nothing
    assert path.read_text().count("2026-12-31") == 1


def test_every_trade_opens_on_a_real_map(page):
    for t in page[0] + page[1]:
        chain, route = t["route"].split("-", 1)
        data = json.loads((run.WEB / "data" / f"{chain}.json").read_text(encoding="utf-8"))
        assert route.startswith("c-") or any(r["id"] == route for r in data["routes"]), t["route"]


def test_rules_and_costs_are_sourced():
    assert all(r[2].startswith("https://") for r in trades.RULES)
    assert all(v[1] and v[0] > 0 for v in trades.ASSUMED.values())
