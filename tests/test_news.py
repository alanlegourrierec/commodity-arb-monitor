"""News: what a rule reads in a headline, where the push goes next, and the events typed by hand."""

import csv
import json
import re
from datetime import date, timedelta
from pathlib import Path

import pytest
import requests

import run
from arb import news, opened

ROOT = Path(__file__).parent.parent
FIXTURES = Path(__file__).parent / "fixtures"
HEADLINES = [(row["title"], row["expected"]) for row in csv.DictReader(
    (FIXTURES / "headlines.csv").read_text(encoding="utf-8").splitlines(), delimiter="|", quoting=csv.QUOTE_NONE)]
EVENTS = json.loads((ROOT / "data" / "news.json").read_text(encoding="utf-8"))
SECTIONS = json.loads((ROOT / "data" / "balance.json").read_text(encoding="utf-8"))["sections"]
TODAY = date(2026, 12, 31)


def push(title, kind):
    return {e["market"]: e["push"] for e in news.effects(title) if e["kind"] == kind}


# ---- one headline

@pytest.mark.parametrize("title,expected", HEADLINES)
def test_a_real_headline_is_read_the_way_a_trader_would(title, expected):
    wanted = {word[:-2]: int(word[-2:]) for word in expected.split()}
    assert push(title, "direct") == wanted
    if not wanted:
        assert news.effects(title) == []                     # nothing plain, so nothing on the page


def test_a_mill_that_makes_less_steel_lifts_steel_and_weighs_on_its_raw_materials():
    title = "Global steel production fell by 2.4% y/y in November"
    assert push(title, "direct") == {"steel": 1}
    assert push(title, "indirect") == {"ore": -1, "coking": -1}
    # a price that rises is good for both ends
    assert push("Steel prices rise in Europe", "indirect") == {"ore": 1, "coking": 1}


def test_a_refinery_that_stops_buys_less_crude():
    assert push("Refinery outage hits Rotterdam", "indirect") == {"diesel": 1, "gasoline": 1, "crude": -1}


def test_dear_gas_travels_to_coal_steel_and_aluminium_but_not_from_the_us():
    assert push("European gas prices jump", "indirect") == {"coal": 1, "aluminium": 1, "steel": 1}
    assert push("US natural gas prices jump", "indirect") == {}


def test_bunkers_follow_the_price_of_crude_and_not_every_oil_story():
    assert push("Oil prices fall", "indirect") == {"diesel": -1, "gasoline": -1, "tankers": -1, "product-tankers": -1, "dry-bulk": -1}
    assert push("Crude stocks rise", "indirect") == {"diesel": -1, "gasoline": -1}


def test_a_strait_pushes_every_cargo_unless_the_headline_names_one():
    everything = push("Drone Attack Kills Indian Seafarer in Strait of Hormuz", "indirect")
    assert everything == {"crude": 1, "diesel": 1, "gas": 1, "aluminium": 1}
    assert push("Drone Attack Kills Indian Seafarer in Strait of Hormuz", "direct") == {"tankers": 1, "product-tankers": 1}
    assert news.effects("Iraq Tests Hormuz Bypass With Second Oil Cargo Through Syria")[0]["stage"] == "Logistics"
    assert len(news.effects("Iraq Tests Hormuz Bypass With Second Oil Cargo Through Syria")) == 1


def test_the_chain_only_links_things_that_exist():
    for source, target, how, stage, why in news.CHAIN:
        assert source in news.TOPICS and target in news.MARKETS and how in ("price", "cost", "pull", "flow")
        assert stage and why.endswith(".") and not re.search(r"[:;—–]", why)
    assert {s["id"] for s in SECTIONS} == set(news.MARKETS)


# ---- the feeds

RSS = """<?xml version="1.0"?><rss version="2.0"><channel><title>Feed</title>
<item><title>Oil prices fall</title><link>https://a.example/1</link><pubDate>Wed, 30 Dec 2026 10:00:00 +0000</pubDate></item>
<item><title>Iron ore &amp; steel week</title><link>http://a.example/2?utm_source=rss&amp;utm_medium=feed</link><pubDate>Tue, 29 Dec 2026 10:00:00 GMT</pubDate></item>
<item><title>Copper jumps</title><link>javascript:alert(1)</link><pubDate>Tue, 29 Dec 2026 10:00:00 GMT</pubDate></item>
<item><title>Copper soars</title><link>https://a.example/4</link><pubDate>some day</pubDate></item>
<item><title>Copper gains</title><link>https://a.example/5</link><pubDate>Mon, 30 Nov 2026 10:00:00 GMT</pubDate></item>
</channel></rss>"""


class Reply:
    def __init__(self, text):
        self.content = text.encode()

    def raise_for_status(self):
        pass


def test_a_feed_gives_titles_links_and_days_and_nothing_else():
    rows = news.parse_feed(RSS.encode(), "Paper", TODAY)
    assert [r["title"] for r in rows] == ["Oil prices fall", "Iron ore & steel week", "Copper gains"]
    assert rows[0] == dict(title="Oil prices fall", url="https://a.example/1", source="Paper", date="2026-12-30")
    assert rows[1]["url"] == "https://a.example/2"


@pytest.mark.parametrize("text", ['<!DOCTYPE x [<!ENTITY a "b">]><rss><channel/></rss>', "<html>", "x" * (news.MAX_BYTES + 1)])
def test_a_page_that_is_not_a_plain_feed_is_refused(text):
    with pytest.raises((ValueError, news.ET.ParseError)):
        news.parse_feed(text.encode(), "Paper", TODAY)


def test_a_feed_that_fails_leaves_the_older_headlines(tmp_path):
    path = tmp_path / "news_feed.json"

    def down(url, **kwargs):
        raise requests.ConnectionError("no route")

    def up(url, **kwargs):
        if "gcaptain" not in url:
            return down(url)
        return Reply(RSS)

    first = news.update_feed(path, TODAY, get=up)
    assert [i["title"] for i in first["items"]] == ["Oil prices fall"]        # the others are too old or say nothing plain
    assert first["fetched"] == "2026-12-31" and first["feeds"] == 1
    later = news.update_feed(path, TODAY + timedelta(days=2), get=down)
    assert later["items"] == first["items"] and later["fetched"] == "2026-12-31"
    assert news.update_feed(path, TODAY + timedelta(days=20), get=up)["items"] == []


# ---- the events typed by hand

def test_every_event_is_sourced_dated_and_names_real_markets():
    assert date.fromisoformat(EVENTS["written"])
    assert len({e["id"] for e in EVENTS["events"]}) == len(EVENTS["events"])
    for e in EVENTS["events"]:
        assert date.fromisoformat(e["date"]) and e["url"].startswith("https://")
        assert re.search(r", \d{1,2} [A-Z][a-z]{2} 20\d\d$", e["source"]), e["source"]
        assert len(e["title"]) <= 70 and len(e["text"]) <= 200 and e["push"], e["id"]
        assert len({p["market"] for p in e["push"]}) == len(e["push"])
        for p in e["push"]:
            assert p["market"] in news.MARKETS and p["dir"] in ("up", "down") and p["kind"] in ("direct", "indirect"), e["id"]
        for text in [e["title"], e["text"]] + [p["why"] for p in e["push"]] + [p["stage"] for p in e["push"]]:
            assert not re.search(r"[:;—–]", text), text


# ---- the page

def item(title, day="2026-12-30", url=None, source="Paper"):
    return dict(title=title, url=url or f"https://a.example/{abs(hash(title))}", source=source, date=day)


def test_the_page_shows_each_story_once_and_only_while_it_is_fresh():
    event = dict(id="e", date="2026-12-29", title="Iraq trucks crude to Syria to avoid Hormuz", text="A second cargo left Tartous.",
                 source="Paper, 29 Dec 2026", url="https://a.example/event",
                 push=[dict(market="crude", dir="down", kind="direct", stage="Supply", why="More supply.")])
    old = dict(event, id="old", date="2026-11-20", url="https://a.example/old")
    feed = dict(fetched="2026-12-31", items=[
        item("Oil prices fall", "2026-12-30"), item("Oil jumps", "2026-12-28"),                      # one price move, the latest
        item("Iraq Tests Hormuz Bypass With Second Oil Cargo Through Syria"),                         # told by the event
        item("Anything at all about oil exports falling", url="https://a.example/event"),              # the article of the event
        item("Crude stocks rise", "2026-12-20")])                                                      # too old
    page = news.assemble(dict(written="2026-12-31", events=[event, old]), feed, [dict(id="crude", name="Crude oil", group="Energy")], TODAY)
    crude = page["markets"][0]
    assert [e["title"] for e in crude["direct"]["events"]] == [event["title"]]
    assert [h["title"] for h in crude["direct"]["headlines"]] == ["Oil prices fall"]
    assert (crude["up"], crude["down"]) == (0, 2)
    assert [e["id"] for e in page["events"]] == ["e"] and page["headlines"] == 1


def test_a_price_that_goes_up_and_down_in_a_week_counts_once_everywhere():
    rows = [dict(e, title=t, url=t, source="Paper", date=d) for d, t in (("2026-12-30", "Oil prices fall"), ("2026-12-28", "Brent jumps"))
            for e in news.effects(t) if e["market"] == "dry-bulk"]
    assert len(rows) == 2 and [r["title"] for r in news.pick(rows, 5)] == ["Oil prices fall"]


def test_the_same_reason_is_not_given_more_than_twice():
    titles = ["Drone hits tanker off Oman", "Two ships struck off Iraq", "Cargo ship ablaze in Strait of Hormuz", "Vessel seized in Gulf of Oman"]
    rows = [dict(e, title=t, url=t, source="Paper", date="2026-12-30") for t in titles for e in news.effects(t) if e["market"] == "aluminium"]
    assert len(rows) == 4 and len(news.pick(rows, 5)) == 2


# ---- the open arbs

def arb(route_id, status, margin, freight=10.0, limit=None, unit="$/t", pnl=None):
    return dict(route_id=route_id, route=route_id, status=status, margin=margin, freight=freight, threshold=2.0, unit=unit, page="bulk.html",
                breakeven_freight=freight + margin if limit is None else limit, pnl_musd=margin * 0.05 if pnl is None else pnl, vessel="Ship")


def test_the_box_says_how_long_an_arb_has_been_open_and_what_could_open_next():
    days = ["2026-12-28", "2026-12-29", "2026-12-30"]
    past = {"ALWAYS": ["Open"] * 3, "BACK": ["Closed", "Open", "Open"], "NEW": ["Closed"] * 3, "NEAR": ["Closed"] * 3, "FAR": ["Closed"] * 3}
    history = [dict(date=d, route_id=k, status=s) for k, v in past.items() for d, s in zip(days, v)]
    trades = [arb("ALWAYS", "Open", 5.0), arb("BACK", "Open", 8.0), arb("NEW", "Open", 3.0), arb("NEAR", "Closed", -0.5), arb("FAR", "Closed", -9.0)]
    box = opened.box(trades, history, "2026-12-31", [dict(id="coal", name="Coal", up=2, down=1, routes=[dict(route_id="BACK")])])
    assert [r["route"] for r in box["rows"]] == ["BACK", "ALWAYS", "NEW"]                       # the largest cargo profit first
    assert {r["route"]: (r["since"], r["always"]) for r in box["rows"]} == {
        "BACK": ("2026-12-29", False), "ALWAYS": ("2026-12-28", True), "NEW": (None, False)}
    assert box["rows"][0]["room"] == pytest.approx(0.6)                                          # 18 less the 2 of threshold, on 10
    assert [r["route"] for r in box["near"]] == ["NEAR"] and box["near"][0]["room"] == pytest.approx(-0.25)
    assert box["rows"][0]["news"]["id"] == "coal" and box["rows"][1]["news"] is None
    assert box["rows"][0]["lot"] == "50 kt" and opened.lot(arb("X", "Open", 2.0, unit="$/bbl", pnl=1.07)) == "0.54 Mbbl"


def test_both_pages_are_built(tmp_path):
    out = tmp_path / "site"
    run.main(["--prices-file", str(FIXTURES / "prices_2026-11-12.json"), "--no-history", "--out", str(out)])
    home, page = ((out / name).read_text(encoding="utf-8") for name in ("index.html", "news.html"))
    assert "Open this morning" in home and 'href="news.html"' in home
    assert page.count('class="feed"') == len(news.MARKETS) and "Indirect, through the chain" in page
