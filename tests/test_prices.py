"""Prices of the day and forward curves."""

from datetime import date, timedelta

import pytest
import requests

from arb import prices
from tests import fakes

TODAY = date.fromisoformat(fakes.MARKET["day"])


@pytest.fixture(scope="module")
def market():
    return prices.Market(prices.fetch_curves(TODAY.isoformat(), fakes.scanner), TODAY, 1.17)


def bar(day):
    """Opening time of the daily bar of a session, the evening before."""
    from datetime import datetime, timezone
    return datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp() - 3600


def test_a_price_is_the_last_settlement_and_never_a_live_one():
    # the session of the day is open, so the price is the one of the day before
    assert prices.settlement("2026-12-31", 90.0, 88.0, bar("2026-12-31"), 85.0, bar("2026-12-30")) == (88.0, "2026-12-30", 3.0)
    # the session is over
    assert prices.settlement("2026-12-31", 88.0, 85.0, bar("2026-12-30"), 84.0, bar("2026-12-29")) == (88.0, "2026-12-30", 3.0)
    assert prices.settlement("2026-12-31", 88.0) == (88.0, None, None)


def test_the_changes_are_put_on_the_settlement():
    row = {"d": ["X", 110.0, 100.0, bar("2026-12-31"), 80.0, bar("2026-12-30"), 10.0, 37.5, None, 120.0, 90.0]}
    q = prices.quote(row, "2026-12-31")
    assert q["v"] == 100.0 and q["d"] == "2026-12-30" and q["day"] == 25.0
    assert q["w"] == 0.0 and q["m"] == 25.0 and q["y"] is None          # the feed counts from 110, the page from 100
    assert (q["lo"], q["hi"]) == (90.0, 120.0)


def test_the_board_has_every_family_and_no_hole():
    board = prices.fetch_board(TODAY.isoformat(), fakes.scanner)
    assert list(board) == ["Energy", "Ferrous", "Non-ferrous"]
    assert sum(len(v) for v in board.values()) == sum(len(v) for v in prices.BOARD.values())
    assert all(r["v"] > 0 and r["lo"] <= r["v"] <= r["hi"] for v in board.values() for r in v)


def test_a_feed_that_is_down_gives_an_empty_board_and_not_a_crash():
    def down(*a, **k):
        raise requests.ConnectionError("no route")
    assert all(v == [] for v in prices.fetch_board("2026-12-31", down).values())
    assert prices.fetch_curves("2026-12-31", down) == {} and prices.fetch_euro("2026-12-31", down) is None


def test_a_curve_is_read_between_two_contracts_and_kept_flat_past_its_ends():
    curve = [dict(contract="NCFF2027", close=100.0, expiry="2027-01-29", day="2026-12-30"), dict(contract="NCFG2027", close=131.0, expiry="2027-02-26", day="2026-12-30")]
    m = prices.Market({"NEWC": curve}, date(2027, 1, 10))
    assert m.at("NEWC", 5) == 100.0 and m.at("NEWC", 0) == 100.0         # a monthly swap sits on the 15th
    assert m.at("NEWC", 6) == pytest.approx(101.0) and m.at("NEWC", 400) == 131.0
    assert m.at("BRENT", 30) is None and m.strip("NEWC") == [["2027-01", 100.0], ["2027-02", 131.0]]


def test_a_thin_contract_moves_with_its_neighbour():
    rows = [dict(day="2026-12-30", move=2.0, close=50.0), dict(day="2026-12-29", move=None, close=49.0)]
    assert prices.align(rows)[1]["close"] == 51.0


def test_the_end_of_a_month_is_not_a_move_of_the_price():
    # the December contract ended at 88.3, so the feed shows January and counts its change from December
    curves = {"IRON_ORE_62": [dict(contract="TIOZ2026", close=88.3, expiry="2027-01-04", day="2026-12-30", move=-.2, w=-.8, m=-3.5),
                              dict(contract="TIOF2027", close=83.6, expiry="2027-02-01", day="2026-12-30", move=-.53, w=-1.8, m=None)]}
    ore = dict(k="ore", v=83.6, d="2026-12-30", day=-5.5, w=-6.0, m=-7.7, y=-21.1)
    r = prices.one_contract({"Ferrous": [dict(ore)]}, curves)["Ferrous"][0]
    assert (r["day"], r["w"], r["m"], r["y"]) == (-.6, -1.8, -7.7, -21.1)
    # a contract that did not trade that day, or a curve that failed, leaves the figures of the feed
    assert prices.one_contract({"Ferrous": [dict(ore, d="2026-12-29")]}, curves)["Ferrous"][0]["day"] == -5.5
    assert prices.one_contract({"Ferrous": [dict(ore)]}, {})["Ferrous"][0]["day"] == -5.5


def test_every_price_of_the_board_is_a_contract_of_a_curve():
    known = {(c["exchange"], c["root"]) for c in prices.CURVES.values()}
    assert {tuple(r[1].removesuffix("1!").split(":")) for rows in prices.BOARD.values() for r in rows} <= known


def test_every_curve_answers(market):
    assert set(market.curves) == set(prices.CURVES)
    for key in prices.CURVES:
        assert market.at(key, 30) > 0, key


def test_an_expired_contract_still_prices_its_month(tmp_path):
    path = tmp_path / "settled.csv"
    curve = {"TTF": [dict(contract="TFMZ2026", close=80.0, expiry="2026-11-27")]}
    prices.with_settled(curve, path, date(2026, 11, 26))
    later = prices.with_settled({"TTF": [dict(contract="TFMF2027", close=64.0, expiry="2026-12-30")]}, path, date(2026, 12, 10))
    assert [c["contract"] for c in later["TTF"]] == ["TFMZ2026", "TFMF2027"]
    assert "TFMZ2026" not in str(prices.with_settled({}, path, date(2026, 11, 27) + timedelta(days=prices.SETTLED_DAYS + 1)))
