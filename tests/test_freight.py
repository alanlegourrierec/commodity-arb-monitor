"""Freight from the two funds, and the cost of a voyage."""

import json
from datetime import date
from pathlib import Path

import pytest
import requests

import run
from arb import freight, prices
from tests import fakes

TODAY = date.fromisoformat(fakes.MARKET["day"])


@pytest.fixture
def market():
    return prices.Market(prices.fetch_curves(TODAY.isoformat(), fakes.scanner), TODAY, 1.17)


@pytest.fixture
def rates(market, tmp_path):
    return freight.summary(freight.update(tmp_path / "freight.csv", market, TODAY, fakes.funds), TODAY)


def test_a_fund_gives_each_contract_its_month_and_its_price():
    day, held = freight.fetch_fund("BWET", get=fakes.funds)
    assert day == "2026-12-31" and held["td3c", "2027-01"] == pytest.approx(163.276)
    assert {k for k, _ in held} == {"td3c", "td20"}
    assert {k for k, _ in freight.fetch_fund("BDRY", get=fakes.funds)[1]} == {"cape", "pmx", "smx"}


def test_the_site_shows_seven_rates_with_their_change(rates):
    assert list(rates) == ["cape", "pmx", "smx", "td3c", "td20", "tc20", "fbx"]
    cape = rates["cape"]
    assert (cape["v"], cape["m"], cape["d"]) == (35579.0, "2027-01", "2026-12-31") and len(cape["next"]) == 3
    assert cape["w"] is not None and cape["mo"] is not None           # the first run reads a week and a month back
    assert rates["tc20"]["w"] is None                                 # CME has no past here, so nothing is said


def test_a_fund_that_fails_keeps_its_last_day(market, tmp_path):
    path = tmp_path / "freight.csv"
    first = freight.update(path, market, TODAY, fakes.funds)

    def down(*a, **k):
        raise requests.ConnectionError("no route")
    later = freight.update(path, market, date(2027, 1, 2), down)
    assert {k: v for k, v in later.items() if k[1] in freight.RATES} == {k: v for k, v in first.items() if k[1] in freight.RATES}
    assert freight.summary(later, date(2027, 1, 2))["cape"]["d"] == "2026-12-31"


def test_the_chart_of_the_funds_keeps_its_last_points(tmp_path):
    path = tmp_path / "funds.json"
    path.write_text(json.dumps({"BDRY": [["2026-12-30", 15.0]]}), encoding="utf-8")

    def limited(fund):
        raise RuntimeError("too many requests")
    assert freight.with_last(freight.fetch_funds_history(limited), path) == {"BDRY": [["2026-12-30", 15.0]]}
    assert set(freight.with_last(freight.fetch_funds_history(fakes.history), path)) == {"BDRY", "BWET"}


def test_a_voyage_adds_up(market, rates):
    ships = freight.Ships(run.WEB / "data" / "market.json", rates, market)
    v, s, fuel = ships.voyage("cape", 3555, 190_000, 35579.0), ships.ship["cape"], ships.fuel("sg")
    sea = 2 * 3555 / s["kn"] / 24
    assert v["per_t"] == pytest.approx((35579 * (sea + s["port"]) + sea * s["fuel"] * fuel + s["cost"]) / 190_000)
    assert v["laden"] == pytest.approx(sea / 2) and v["ets"] == 0
    assert ships.voyage("smx", 1617, 55_000, 1.0)["laden"] == pytest.approx(1617 / ships.ship["smx"]["kn"] / 24)      # a small ship finds its next cargo there


def test_a_tanker_rate_becomes_a_hire_and_gives_the_rate_back(market, rates):
    ships = freight.Ships(run.WEB / "data" / "market.json", rates, market)
    for key in ("td3c", "td20", "tc20"):
        b, month = ships.bench[key], tuple(int(x) for x in rates[key]["m"].split("-"))
        back = ships.voyage(b["m"], b["nm"], b["cargo"], ships.hire(key, month), b["f"])["per_t"]
        assert back == pytest.approx(rates[key]["v"], rel=.001), key


def test_the_voyages_of_the_page_are_those_of_the_map(market, rates):
    ships = freight.Ships(run.WEB / "data" / "market.json", rates, market)
    rows = run.voyages(ships, rates, prices.fetch_board(TODAY.isoformat(), fakes.scanner))
    assert len(rows) == len(run.VOYAGES)
    for v in rows:
        chain, route = v["route"].split("-", 1)
        data = json.loads((Path(run.WEB) / "data" / f"{chain}.json").read_text(encoding="utf-8"))
        assert route.startswith("c-") or any(r["id"] == route for r in data["routes"]), v["route"]
        assert v["v"] > 0 and (v["pct"] is None or 0 < v["pct"] < 100)
