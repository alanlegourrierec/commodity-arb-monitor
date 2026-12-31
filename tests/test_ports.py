"""Ships counted by satellite and the weekly US stocks."""

import json
from datetime import date, timedelta

import pytest
import requests

from arb import ports, stocks

GROUPS = {
    "ORE": dict(label="Ore ports", field="export_dry_bulk", ports={1: "North", 2: "South"}),
    "LNG": dict(label="Gas port", field=ports.CALLS, dark=True, ports={3: "Gas port"}),
}


def weeks(first_sunday, n, **fields):
    return {(first_sunday + timedelta(weeks=i)).isoformat(): dict(days=7, **fields) for i in range(n)}


def test_only_complete_weeks_count():
    rows = [dict(date=(date(2026, 11, 2) + timedelta(days=i)).isoformat(), export_dry_bulk=1000) for i in range(8)]
    assert ports.weekly(rows, ["export_dry_bulk"]) == {"2026-11-08": dict(days=7, export_dry_bulk=7000)}
    stamps = [dict(date=1793577600000 + i * 86_400_000, export_dry_bulk=1) for i in range(7)]
    assert list(ports.weekly(stamps, ["export_dry_bulk"])) == ["2026-11-08"]


def test_groups_are_compared_with_the_same_weeks_a_year_ago():
    first = date(2025, 10, 5)
    by_port = {1: weeks(first, 57, export_dry_bulk=2_000_000, portcalls_tanker=0), 2: weeks(first, 57, export_dry_bulk=1_000_000, portcalls_tanker=0),
               3: weeks(first, 57, export_dry_bulk=0, portcalls_tanker=6)}
    for week in list(by_port[1])[-4:]:
        by_port[1][week]["export_dry_bulk"] = 1_000_000            # the north port halves in the last four weeks
    ore, gas = (ports.flows(ports.build(by_port, GROUPS), GROUPS)[k] for k in ("ORE", "LNG"))
    assert (ore["now"], ore["chg"], ore["u"]) == (2.0, -33, "Mt a week") and ore["ports"][0] == dict(n="North", now=1.0, ago=2.0)
    assert (gas["now"], gas["u"], gas["dark"]) == (6.0, "calls a week", True)


def test_a_service_that_is_down_keeps_the_last_file(tmp_path, monkeypatch):
    monkeypatch.setattr(ports.time, "sleep", lambda s: None)
    path = tmp_path / "file.json"
    path.write_text(json.dumps(dict(weeks={"Hormuz": [dict(week="2026-12-27", n_total=14, n_tanker=7, n_dry_bulk=0)]})), encoding="utf-8")

    class Busy:
        def get(self, *a, **k):
            class R:
                raise_for_status = staticmethod(lambda: None)
                json = staticmethod(lambda: {"error": {"message": "Too many requests"}})
            return R
    kept = ports.update_straits(path, date(2026, 12, 31), Busy())
    line = ports.straits(kept)
    assert [(s["k"], s["now"], s["chg"]) for s in line] == [("hormuz", 2.0, None)]
    assert ports.update_flows(path, date(2026, 12, 31), Busy()) == kept


# ---- the EIA

HEAD = "Sourcekey,Frequency,Date,Value\n"


def report(week, stocks_, run=16900):
    return HEAD + f"WCESTUS1,Weekly,{week},{stocks_}\nWCRRIUS2,Weekly,{week},{run}\nWCRRIUS2,4-Week Average,{week},1\nOTHER,Weekly,{week},5\n"


class Site:
    def __init__(self, text=None, gas=None):
        self.text, self.gas = text, gas

    def get(self, url, timeout=0):
        body = self.gas if url == stocks.STORAGE else self.text
        if body is None:
            raise requests.ConnectionError("no route")

        class R:
            content = ("\ufeff" + body).encode("utf-8")
            raise_for_status = staticmethod(lambda: None)
        return R


GAS = json.dumps(dict(current_week="2026-12-18", week_ago="2026-12-11", year_ago="2025-12-18",
                      series=[dict(name="total lower 48 states", calculated={"5yr-avg": 3400}, data=[["2026-12-18", 3655], ["2026-12-11", 3756], ["2025-12-18", 3438]])]))


def test_a_week_is_added_and_the_year_before_is_read_from_the_file(tmp_path):
    path, gas_path = tmp_path / "us_stocks.csv", tmp_path / "us_gas.json"
    stocks.update(path, gas_path, Site(report("2025-12-26", 420000)))
    stocks.update(path, gas_path, Site(report("2026-12-18", 423300)))
    weeks_, gas = stocks.update(path, gas_path, Site(report("2026-12-25", 428300), GAS))
    crude, refinery, storage = stocks.rows(weeks_, gas, ["crude_stocks", "refinery_input", "gas_storage"])
    assert (crude["v"], crude["w"], crude["y"], crude["week"]) == (428.3, 5.0, 2.0, "2026-12-25")
    assert len(crude["line"]) == 104 and crude["line"][-1] == 428.3 and crude["line"][51] == 420.0
    assert refinery["v"] == 16900 and "line" not in refinery
    assert (storage["v"], storage["w"], storage["y"], storage["normal"]) == (3655, -101, 6.3, 7.5)
    kept, gas = stocks.update(path, gas_path, Site())                  # both files are down
    assert max(kept) == "2026-12-25" and gas["value"] == 3655


@pytest.mark.parametrize("text", ["<html>moved</html>", HEAD])
def test_a_page_that_is_not_the_report_changes_nothing(tmp_path, text):
    path = tmp_path / "us_stocks.csv"
    stocks.update(path, tmp_path / "g.json", Site(report("2026-12-25", 428300)))
    before = path.read_text()
    stocks.update(path, tmp_path / "g.json", Site(text))
    assert path.read_text() == before


def test_the_file_of_the_repository_is_fresh_enough_to_compare():
    from run import DATA
    weeks_ = stocks.load(DATA / "us_stocks.csv")
    assert len(weeks_) >= 60 and all(300_000 < w["crude_stocks"] < 600_000 for w in weeks_.values())
