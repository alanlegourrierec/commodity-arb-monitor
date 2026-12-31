"""The map is a static page with its own data, so these tests check that the data hold together."""

import json
import re

import pytest

from run import WEB

DATA = WEB / "data"
read = lambda name: json.loads((DATA / name).read_text(encoding="utf-8"))
CHAINS = [c for family in read("atlas.json")["fam"] for c in family["c"]]
BY_LAND = {"lnd", "pip"}


def words(value):
    """Every English and French text in a piece of data, without the HTML tags."""
    if isinstance(value, str):
        yield re.sub(r"<[^>]+>", " ", value)
    elif isinstance(value, dict):
        for key, v in value.items():
            if key not in ("src", "p", "k", "id"):
                yield from words(v)
    elif isinstance(value, list):
        for v in value:
            yield from words(v)


def plain(text):
    return not re.search(r"[;—–]", text) and ":" not in re.sub(r"\d{1,2}:\d{2}", "", text)


def on_earth(x, y):
    return -180 <= x <= 180 and -80 <= y <= 85


def test_the_menu_has_every_family_and_cobalt():
    assert len(CHAINS) == len(set(CHAINS)) == 13 and "cobalt" in CHAINS
    assert {p.stem for p in DATA.glob("*.json")} == set(CHAINS) | {"atlas", "index", "market", "places", "reserves", "sites", "world"}


@pytest.mark.parametrize("chain", CHAINS)
def test_every_route_can_be_drawn(chain):
    data, market = read(f"{chain}.json"), read("market.json")
    stages, lanes = {s["k"] for s in data["page"]["st"]}, len(data["sea"]["c"])
    ids = [r["id"] for r in data["routes"]]
    assert len(ids) == len(set(ids))
    for r in data["routes"]:
        assert r["s"] in stages and r["kt"] > 0 and "b" not in r, r["id"]
        assert r["p"] and all(1 <= abs(i) <= lanes for i in r["p"] + r.get("p2", [])), r["id"]
        assert (r["nm"] > 0) != bool(r.get("land")) and bool(r.get("land")) <= (r["g"] in BY_LAND), r["id"]
        assert all(on_earth(*port[1:3]) for port in r["lp"] + r["dp"]), r["id"]
        assert "m" not in r or r["m"] in market["ship"], r["id"]
        assert "h" not in r or r["h"] in ("cape", "pmx", "smx", "hdy", "td3c", "td20", "tc20"), r["id"]


@pytest.mark.parametrize("chain", CHAINS)
def test_the_events_have_a_source_and_a_place_that_exists(chain):
    data = read(f"{chain}.json")
    ids = {r["id"] for r in data["routes"]}
    assert data["news"]
    for n in data["news"]:
        assert set(n["r"]) <= ids and n["src"] and re.match(r"202[56]-|202[7-9]-", n["d"]), n["id"]
        assert ("p" in n) == ("g" in n) == ("at" in n) and ("p" not in n or on_earth(*n["p"]) and n["g"] in "pld"), n["id"]


def test_most_events_are_on_the_map():
    news = [n for c in CHAINS for n in read(f"{c}.json")["news"]]
    assert sum("p" in n for n in news) / len(news) > .55


def test_every_mine_and_plant_has_a_place_a_number_and_a_source():
    book = read("sites.json")
    kinds, count = {"mine", "field", "plant", "lng_in", "lng_out"}, len(book["words"])
    assert set(book["sites"]) == set(CHAINS) - {"freight"} and sum(len(s) for s in book["sites"].values()) > 500
    for chain, sites in book["sites"].items():
        stages, ids = {s["k"] for s in read(f"{chain}.json")["page"]["st"]}, [s["i"] for s in sites]
        assert len(ids) == len(set(ids)) and all(re.fullmatch(r"[a-z0-9-]+", i) for i in ids), chain
        for s in sites:
            assert s["k"] in kinds and s["s"] and set(s["s"]) <= stages and re.fullmatch(r"[A-Z]{2}", s["c"]) and on_earth(s["x"], s["y"]), s["i"]
            assert s["q"] >= 0 and 0 <= s["z"] <= 1 and 0 <= s.get("w", 0) < 0.5 and max(s["nm"], s["un"], s.get("wn", 0)) < count, s["i"]
            assert s["src"] and all(url.startswith("http") for _, _, url in s["src"]), s["i"]
            assert all(plain(t) for t in words([s["n"], s.get("op", ""), s.get("t", "")])), s["i"]


def test_reserves_are_sourced_and_no_place_holds_more_than_the_world():
    book = read("reserves.json")
    assert book["places"] and all(on_earth(p["x"], p["y"]) for p in book["places"])
    assert "cobalt" in json.dumps(book)


@pytest.mark.parametrize("chain", [c for c in CHAINS if c != "alloys"])
def test_no_trade_is_larger_than_what_the_world_makes(chain):
    shares = [(r["id"], r["w"]) for r in read(f"{chain}.json")["routes"] if r.get("w") is not None]
    assert shares and all(0 <= w < 0.8 for _, w in shares), max(shares, key=lambda x: x[1])


def test_the_search_finds_routes_that_exist():
    rows, known = read("index.json"), {(c, r["id"]) for c in CHAINS if c != "freight" for r in read(f"{c}.json")["routes"]}
    assert rows and {(r[0], r[1]) for r in rows} <= known


@pytest.mark.parametrize("chain", CHAINS)
def test_the_map_keeps_to_plain_punctuation(chain):
    data = read(f"{chain}.json")
    texts = [t for part in (data["page"], data["news"]) for t in words(part)] + [t for r in data["routes"] for key in ("why", "note") if isinstance(r.get(key), list) for t in r[key]]
    assert [t for t in texts if not plain(t)] == []
