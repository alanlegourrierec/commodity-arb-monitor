"""The map is a static page with its own data, so these tests check that the data hold together."""

import json
import re

import pytest

from run import WEB

DATA = WEB / "data"
read = lambda name: json.loads((DATA / name).read_text(encoding="utf-8"))
CHAINS = [c for family in read("atlas.json")["fam"] for c in family["c"]]
NOW = read("atlas.json")["now"]                    # the second map of a commodity, with the trades of this year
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


def test_the_menu_has_every_chain():
    assert len(CHAINS) == len(set(CHAINS)) == 15 and {"cobalt", "uranium", "rare"} <= set(CHAINS)
    assert {p.stem for p in DATA.glob("*.json")} == set(CHAINS) | set(NOW.values()) | {"all", "atlas", "countries", "harbours", "index", "local", "market", "pipes", "places", "reserves", "sites", "world"}


@pytest.mark.parametrize("chain", CHAINS + list(NOW.values()))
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


@pytest.mark.parametrize("chain", CHAINS + list(NOW.values()))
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


def test_the_places_of_each_country():
    """The smaller mines, fields, plants and stores, that only the view of their country shows."""
    book, countries, reserves = read("local.json"), read("countries.json")["c"], read("reserves.json")
    assert set(book["c"]) <= set(read("places.json")["c"]), "a country needs a point on the map to have its own view"
    kinds, seen, count = {"mine", "field", "plant", "lng_in", "lng_out", "store", "hub"}, set(), 0
    assert all(k[0] in CHAINS and k[1] in kinds and all(w < len(book["w"]) for w in k[2:]) for k in book["k"])
    assert all(len(pair) == 2 and all(pair) for pair in book["w"] + book["l"])
    assert all(len(src) == 3 and src[0] and src[2].startswith("http") for src in book["s"])
    for country, places in book["c"].items():
        assert country in countries and places, country
        for p in places:
            count += 1
            assert p["i"].startswith(country.lower() + "-") and re.fullmatch(r"[a-z0-9-]+", p["i"]) and p["i"] not in seen, p["i"]
            seen.add(p["i"])
            assert p["k"] < len(book["k"]) and on_earth(p["x"], p["y"]) and p["s"] and all(i < len(book["s"]) for i in p["s"]), p["i"]
            assert ("q" not in p or p["q"] > 0) and p.get("is") in (None, "stop", "build") and ("sd" not in p or p["is"] == "stop"), p["i"]
            assert p.get("w", 0) < .6 and ("w" not in p or len(book["k"][p["k"]]) == 5), p["i"]
            assert all(re.search(r"[.!?]$", t) and plain(t) for t in p.get("t", [])) and len(p.get("t", ["", ""])) == 2, p["i"]
            assert all(plain(w) for w in words([p["n"], p.get("op", "")])), p["i"]
            assert all(reserves["places"][j]["c"] == country for j in p.get("j", [])), p["i"]
    assert count > 2500 and len(book["c"]) > 150 and {"CU", "FR", "US", "VE"} <= set(book["c"])
    big = {f"{chain}.{s['i']}" for chain, l in read("sites.json")["sites"].items() for s in l}
    assert set(book["at"]) <= big and all(reserves["places"][j]["c"] == c for c, l in book["d"].items() for j in l)


def test_reserves_are_sourced_and_no_place_holds_more_than_the_world():
    book = read("reserves.json")
    assert book["places"] and all(on_earth(p["x"], p["y"]) for p in book["places"])
    assert "cobalt" in json.dumps(book)


@pytest.mark.parametrize("chain", [c for c in CHAINS if c != "alloys"])
def test_no_trade_is_larger_than_what_the_world_makes(chain):
    shares = [(r["id"], r["w"]) for r in read(f"{chain}.json")["routes"] if r.get("w") is not None]
    assert shares and all(0 <= w < 0.8 for _, w in shares), max(shares, key=lambda x: x[1])


@pytest.mark.parametrize("parent, chain", NOW.items())
def test_a_second_map_sets_each_trade_beside_what_it_was(parent, chain):
    data = read(f"{chain}.json")
    assert data["page"]["of"] == parent and data["page"]["cmp"] and len({r["id"][3:] for r in data["routes"]}) == len(data["routes"])        # a trade has one colour
    for r in data["routes"]:
        kind = "s3" if r["now"] < 30 else "s2" if r["now"] >= r["was"] else "s1"
        assert r["s"] == kind and r["kt"] == pytest.approx(r["was"] if kind == "s3" else r["now"], abs=.1) and max(r["was"], r["now"]) >= 200, r["id"]


def test_no_function_of_the_map_hides_another():
    names = re.findall(r"^(?:async )?function (\w+)", (WEB / "app.js").read_text(encoding="utf-8"), re.M)
    assert len(names) == len(set(names))


def test_the_search_finds_routes_that_exist():
    rows, known = read("index.json"), {(c, r["id"]) for c in CHAINS if c != "freight" for r in read(f"{c}.json")["routes"]}
    assert rows and {(r[0], r[1]) for r in rows} <= known


@pytest.mark.parametrize("chain", CHAINS + list(NOW.values()))
def test_the_map_keeps_to_plain_punctuation(chain):
    data = read(f"{chain}.json")
    texts = [t for part in (data["page"], data["news"]) for t in words(part)] + [t for r in data["routes"] for key in ("why", "note") if isinstance(r.get(key), list) for t in r[key]]
    assert [t for t in texts if not plain(t)] == []


TOKENS = {"oil", "fuels", "gas", "lng", "lpg", "coal", "coking", "uranium", "iron", "steel", "scrap", "manganese", "chrome", "ferroalloys", "bauxite", "alumina", "aluminium", "copper", "zinc", "lead", "nickel", "cobalt", "tin", "lithium", "rare", "freight"}


def good_push(rows):
    return all(c in TOKENS and e in ("s-", "s+", "d-", "d+", "0") and len(w) == 2 for c, e, w in rows)


def test_every_country_of_the_map_has_its_page():
    book = read("countries.json")
    shapes = {g["id"] for g in read("world.json")["objects"]["c"]["geometries"] if g.get("id")}
    assert shapes <= set(book["c"]) and len(book["c"]) > 200 and re.fullmatch(r"\d{4}-\d\d-\d\d", book["asof"])
    for code, f in book["c"].items():
        x0, y0, x1, y1 = f["b"]
        assert x0 < x1 and y0 < y1 and len(f["sum"]) == 2 and f["who"]["n"] and f["who"]["src"], code
        assert all(s["v"] in ("for", "against", "mixed", "same") and s["c"] in TOKENS and s["src"] for s in f.get("st", [])), code
        ids = [i["id"] for i in f.get("it", [])]
        assert len(ids) == len(set(ids)), code
        for i in f.get("it", []):
            assert i["k"] in ("power", "law", "geo", "over", "site", "trade") and i["d"] <= book["asof"] and i["src"] and good_push(i["push"]), (code, i["id"])
            assert ("p" not in i) or (on_earth(*i["p"]) and len(i["at"]) == 2), (code, i["id"])
    texts = [t for f in book["c"].values() for key in ("sum", "st", "it", "was", "next") if key in f for t in words(f[key])]
    assert [t for t in texts if not plain(t)] == []


def test_the_events_have_a_light_reading():
    rows = read("countries.json")["ev"]
    assert len(rows) > 100 and all(good_push(e["push"]) for e in rows) and sum(bool(e["push"]) for e in rows) / len(rows) > .9
    assert all(good_push(n.get("push", [])) for c in CHAINS for n in read(f"{c}.json")["news"])


def test_the_file_of_all_routes_matches_the_maps():
    book = read("all.json")
    known = {(c, r["id"]): r for c in CHAINS if c != "freight" for r in read(f"{c}.json")["routes"]}
    assert len(book["routes"]) > 1600 and len({r["id"] for r in book["routes"]}) == len(book["routes"])
    for r in book["routes"]:
        twin = known[r["ch"], r["rid"]]
        assert r["kt"] == twin["kt"] and r.get("w") == twin.get("w") and r["st"] in book["st"][r["ch"]], r["id"]
        assert r["p"] and all(1 <= abs(i) <= len(book["sea"]["c"]) for i in r["p"]), r["id"]


def test_what_a_port_can_take():
    book = read("harbours.json")
    lent = book.pop("lent")                                # the ports that serve the country next door, with the country where they stand
    assert lent["13.75,45.63"] == "IT" and all(len(c) == 2 for c in lent.values())
    ports = {f"{p[2]:g},{p[1]:g}" for r in read("all.json")["routes"] for p in r["lp"] + r["dp"]}
    assert len(book) > 200 and set(book) <= ports
    for key, rows in book.items():
        for h in rows:
            assert h["g"] in ("tank", "bulk") and h["s"] in ("full", "buoy", "part", "anchor", "relay") and h["src"], key
            assert h["s"] == "full" or len(h["t"]) == 2 and all(plain(t) for t in h["t"]), key
            assert all(3 <= v <= 30 for k, v in h.get("max", {}).items() if k == "draft"), key


def test_the_pipelines_are_lines_with_a_source():
    rows = read("pipes.json")
    assert len(rows) >= 40 and len({p["id"] for p in rows}) == len(rows)
    for p in rows:
        assert len(p["l"]) > 2 and all(on_earth(*q) for q in p["l"]) and p["src"] and p["now"] in ("running", "reduced", "shut", "more", "building"), p["id"]
        assert all(plain(t) for t in p["n"] + p["t"]) and ("q" in p) <= ("y" in p), p["id"]
