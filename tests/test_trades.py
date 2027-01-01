"""The arbitrages."""

import json
from datetime import date

import pytest

import run
from arb import freight, french, prices, trades
from tests import fakes

TODAY = date.fromisoformat(fakes.MARKET["day"])
PAID = {"copper": dict(v=88.1, m=["2026-08", "2026-09", "2026-10"], t=43016), "coil": dict(v=98.4, m=["2026-08", "2026-09", "2026-10"], t=11102)}


@pytest.fixture(scope="module")
def desk(tmp_path_factory):
    market = prices.Market(prices.fetch_curves(TODAY.isoformat(), fakes.scanner), TODAY, 1.17)
    rates = freight.summary(freight.update(tmp_path_factory.mktemp("f") / "freight.csv", market, TODAY, fakes.funds), TODAY)
    return trades.Desk(market, freight.Ships(run.WEB / "data" / "market.json", rates, market), PAID)


@pytest.fixture(scope="module")
def page(desk):
    return trades.evaluate(desk.m, desk.ships, PAID)


def test_every_trade_adds_up(page):
    full, half = page
    assert len(full) == 8 and len(half) == 3
    for t in full:
        assert t["left"] == pytest.approx(t["sell"][1] - t["buy"][1] - sum(c[1] for c in t["costs"]), abs=.01), t["id"]
        assert t["state"] == ("open" if t["left"] > 0 else "near" if t["left"] / t["sell"][1] > -trades.NEAR else "shut")
        assert {c[2] for c in t["costs"]} <= {"ship", "tax", "other"} and t["load"] == "2027-01-30" < t["land"]
    assert [t["state"] for t in full] == sorted((t["state"] for t in full), key=["open", "near", "shut"].index)


def test_the_us_duty_falls_on_the_full_price(desk):
    alu = trades.alu_us(desk)
    duty = next(c[1] for c in alu["costs"] if c[2] == "tax")
    assert duty == pytest.approx(.5 * alu["buy"][1], abs=.01)            # London price and premium, not the London price alone
    assert next(c for c in trades.copper_us(desk)["costs"] if c[2] == "tax")[0] == "US tariff, 15%"


def test_a_rule_takes_the_year_the_cargo_lands():
    assert [trades.of_year(trades.US_COPPER, y) for y in (2025, 2026, 2027, 2028, 2031)] == [0, 0, .15, .30, .30]


def without(desk, *names):
    return prices.Market({k: v for k, v in desk.m.curves.items() if k not in names}, TODAY, 1.17)


def test_a_missing_price_leaves_the_trade_out(desk):
    full, _ = trades.evaluate(without(desk, "COMEX_COPPER"), desk.ships, PAID)
    assert len(full) == 7 and "copper-eu-us" not in {t["id"] for t in full}


def test_a_ship_without_a_real_price_is_never_guessed(desk):
    full, _ = trades.evaluate(desk.m, desk.ships, {})                                  # customs have nothing to say
    assert {"copper-eu-us", "alu-eu-us", "steel-eu-us"} & {t["id"] for t in full} == set() and len(full) == 5
    full, half = trades.evaluate(without(desk, "FBX_BACK"), desk.ships, PAID)          # no container future, so the page gives what the box may cost
    japan = next(t for t in half if t["id"] == "alu-eu-jp")
    assert "alu-eu-jp" not in {t["id"] for t in full} and "hire" not in japan and japan["state"] in ("shut", "ceiling")


def test_the_ship_is_what_importers_paid(desk):
    cost = lambda t: [c for c in t["costs"] if c[2] == "ship"]
    assert cost(trades.copper_us(desk)) == [["Ship and insurance, as paid from August to October 2026", 88.1, "ship"]]
    assert [c[1] for c in cost(trades.coil_us(desk))] == [30.0, 98.4]
    assert french.SAID["Ship and insurance, as paid from August to October 2026"] == "Navire et assurance, prix payé d’août à octobre 2026"
    one = lambda *m: trades.paid(dict(v=1.0, m=list(m)))[0]
    assert one("2026-10") == "Ship and insurance, as paid in October 2026" and one("2026-11", "2027-01") == "Ship and insurance, as paid from November 2026 to January 2027"
    box = next(c for c in trades.alu_japan(desk)["costs"] if c[2] == "ship")
    assert box[1] == pytest.approx(desk.m.at("FBX_BACK", trades.LOAD) / 26, abs=.01)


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
