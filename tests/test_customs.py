"""What US customs say a cargo paid for its trip. The web is a function, so no real site is ever asked."""

import json
from datetime import date

import requests

from arb import customs

TODAY = date(2026, 12, 31)
BE, PL, CA = 56, 616, 124


def line(partner, code, tonnes, freight, **more):
    """One line of UN Comtrade, for a cargo worth 10,000 dollars a tonne when it leaves."""
    fob = tonnes * 10_000
    return {**dict(partnerCode=partner, cmdCode=code, netWgt=tonnes * 1000, fobvalue=fob, cifvalue=fob + tonnes * freight, partner2Code=0, motCode=0, customsCode="C00"), **more}


def site(months, asked=None):
    """UN Comtrade with what it has for each month."""
    def get(url, params, timeout):
        if asked is not None:
            asked.append(params["period"])

        class Reply:
            raise_for_status = staticmethod(lambda: None)
            json = staticmethod(lambda: {"data": months.get(params["period"], [])})
        return Reply
    return get


def test_a_month_gives_what_the_trip_cost_by_country():
    rows = [line(BE, "740311", 1000, 90), line(BE, "740311", 400, 90, motCode=2100), line(BE, "740311", 700, 90, partner2Code=276), line(BE, "740311", 500, 90, customsCode="C01"),
            line(CA, "740311", 9000, 20), line(BE, "720838", 300, 70), line(BE, "720839", 100, 110), line(PL, "720838", 500, 60), line(PL, "740311", 0, 0)]
    got = customs.read("2026-10", site({"202610": rows}))
    assert got["copper"] == {"BE": [90_000, 1000.0]}                 # the parts of a line are not added to it, and Canada is not Europe
    assert got["coil"] == {"BE": [32_000, 400.0]}                    # the codes of coil are added up, and only those who sail from Antwerp count


def test_the_figure_is_what_most_importers_paid():
    kept = {"2026-08": {"copper": {"BE": [80 * 2000, 2000], "DE": [90 * 1500, 1500], "PL": [365 * 1400, 1400], "NL": [1, 2]}}}
    got = customs.paid(kept, "copper", TODAY)
    assert got == dict(v=90.0, m=["2026-08"], t=4900)                # not the average of 165, which the dear cargoes from Poland pull up
    assert customs.paid(kept, "coil", TODAY) is None


def test_more_months_are_read_when_there_is_too_little():
    month = {"coil": {"BE": [100 * 300, 300]}}
    kept = {f"2026-{m:02}": month for m in range(5, 11)}
    got = customs.paid(kept, "coil", TODAY)
    assert got["t"] == 1200 and got["m"] == ["2026-07", "2026-08", "2026-09", "2026-10"]
    assert customs.paid({"2026-10": month}, "coil", TODAY) is None   # 300 tonnes say nothing


def test_an_old_figure_is_not_shown():
    kept = {"2026-04": {"copper": {"BE": [90 * 5000, 5000]}}}
    assert customs.paid(kept, "copper", TODAY)["v"] == 90
    assert customs.paid(kept, "copper", date(2027, 1, 4)) is None


def test_only_the_months_that_may_have_come_out_are_asked(tmp_path):
    path, asked = tmp_path / "paid.json", []
    path.write_text(json.dumps({"2026-09": {"copper": {"BE": [1, 1]}}}), encoding="utf-8")
    kept = customs.update(path, TODAY, site({"202610": [line(BE, "740311", 1000, 90)]}, asked), pause=lambda s: None)
    assert asked == ["202611", "202610"] and list(kept) == ["2026-09", "2026-10"]                 # November is not out yet
    assert kept["2026-10"] == {"copper": {"BE": [90_000, 1000.0]}} and customs.load(path) == kept


def test_a_refusal_keeps_the_file(tmp_path):
    path = tmp_path / "paid.json"
    path.write_text(json.dumps({"2026-09": {"copper": {"BE": [1, 1]}}}), encoding="utf-8")

    def down(*a, **k):
        raise requests.ConnectionError("no route")
    assert list(customs.update(path, TODAY, down, pause=lambda s: None)) == ["2026-09"]
    assert customs.load(path) == {"2026-09": {"copper": {"BE": [1, 1]}}}


def test_the_figures_of_the_site_look_like_a_freight():
    import run
    kept = customs.load(run.DATA / "paid.json")
    month = date(*map(int, max(kept).split("-")), 1)
    for goods in customs.GOODS:
        got = customs.paid(kept, goods, month)
        assert got and 20 < got["v"] < 300, goods                    # dollars a tonne
