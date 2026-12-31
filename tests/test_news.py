"""News: what a rule reads in a headline, where it happened, and the events typed by hand."""

import csv
import json
import re
from datetime import date, timedelta
from pathlib import Path

import pytest
import requests

from arb import news, places
from run import DATA, WEB

FIXTURES = Path(__file__).parent / "fixtures"
HEADLINES = [(row["title"], row["expected"]) for row in csv.DictReader(
    (FIXTURES / "headlines.csv").read_text(encoding="utf-8").splitlines(), delimiter="|", quoting=csv.QUOTE_NONE)]
EVENTS = news.load_events(DATA / "news.json")
MARKETS = json.loads((DATA / "balance.json").read_text(encoding="utf-8"))["markets"]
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


def test_a_plant_that_refines_something_else_is_not_an_oil_refinery():
    assert push("Alumina refinery in Queensland cuts output", "indirect") == {"aluminium": 1}
    assert push("Nickel refinery fire", "direct").keys() <= {"nickel"}


def test_the_chain_only_links_things_that_exist():
    for source, target, how, stage, why in news.CHAIN:
        assert source in news.TOPICS and target in news.MARKETS and how in ("price", "cost", "pull", "flow")
        assert stage and why.endswith(".") and not re.search(r"[:;—–]", why)
    assert {m["id"] for m in MARKETS} == set(news.MARKETS)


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


# ---- where it happened

@pytest.mark.parametrize("title, place", [
    ("Drone hits tanker in Strait of Hormuz", "Strait of Hormuz"),
    ("Fire shuts Jazan refinery", "Jazan"),
    ("Strike stops copper mine at Escondida", "Escondida"),
    ("Refinery outage hits Rotterdam", "Rotterdam"),
    ("China and India cut coal imports", None),                   # two countries and no clue
    ("Oil prices fall", None),
])
def test_a_headline_is_put_where_it_happened(title, place):
    spot = places.find(news.tidy(title))
    assert (spot["n"] if spot else None) == place


def test_a_mark_says_what_it_touches():
    say = lambda t: places.touches(news.tidy(t), places.find(news.tidy(t)))
    assert [say(t) for t in ("Drone hits tanker in Strait of Hormuz", "Strike stops copper mine at Escondida", "Indonesia bans nickel ore exports")] == ["l", "p", "d"]


# ---- the page

def item(title, day="2026-12-30", url=None):
    return dict(title=title, url=url or "https://a.example/" + re.sub(r"\W+", "-", title), source="Paper", date=day)


def event(**more):
    return dict(dict(id="e", date="2026-12-29", title="Iraq trucks crude to Syria to avoid Hormuz", text="A second cargo left Tartous.", source="Paper, 29 Dec 2026", url="https://a.example/event",
                     push=[dict(market="crude", dir="down", kind="direct", stage="Supply", why="More supply.")]), **more)


def test_a_story_is_told_once_and_only_while_it_is_fresh():
    feed = dict(fetched="2026-12-31", items=[
        item("Oil prices fall", "2026-12-30"), item("Oil jumps", "2026-12-28"),                      # one price move, the latest
        item("Iraq Tests Hormuz Bypass With Second Oil Cargo Through Syria"),                         # told by the event
        item("Anything at all about oil exports falling", url="https://a.example/event"),              # the article of the event
        item("Crude stocks rise", "2026-12-20")])                                                      # too old
    page = news.assemble(dict(written="2026-12-31", events=[event(), event(id="old", date="2026-11-20", url="https://a.example/old")]), feed, TODAY)
    assert [e["id"] for e in page["events"]] == ["e"] and [h["t"] for h in page["heads"]] == ["Oil prices fall"]
    assert page["map"] == [] and page["events"][0]["c"] == ["oil"]


def test_an_event_with_a_place_goes_on_the_maps_it_touches_directly():
    e = event(place=["Tartus", 35.9, 34.9], touches="logistics", push=[
        dict(market="crude", dir="down", kind="direct", stage="Supply", why="More supply."), dict(market="dry-bulk", dir="up", kind="indirect", stage="Bunkers", why="Fuel follows.")])
    page = news.assemble(dict(written="2026-12-31", events=[e]), dict(items=[item("Fire shuts Jazan refinery")]), TODAY)
    assert [(m["at"], m["g"], m["c"]) for m in page["map"]] == [("Tartus", "l", ["oil"]), ("Jazan", "p", ["freight", "oil"])]


def test_the_events_of_the_file_fit_the_map():
    chains = {}
    for e in EVENTS["events"]:
        assert ("place" in e) == ("touches" in e), e["id"]
        if "place" in e:
            name, lon, lat = e["place"]
            assert name and -180 <= lon <= 180 and -60 <= lat <= 80 and e["touches"] in news.KIND, e["id"]
        for same in e.get("same", []):                                                                 # the event the map already tells
            chain, key = same.split(":")
            chains.setdefault(chain, {n["id"] for n in json.loads((WEB / "data" / f"{chain}.json").read_text(encoding="utf-8"))["news"]})
            assert key in chains[chain], same
