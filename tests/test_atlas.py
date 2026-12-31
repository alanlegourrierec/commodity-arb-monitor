"""The atlas is a static page with its own data, so these tests check that the data hold together."""

import json
import re
from pathlib import Path

import pytest

import run

ATLAS = run.ROOT / "atlas"
DATA = ATLAS / "data"
FIXTURE = Path(__file__).parent / "fixtures" / "prices_2026-11-12.json"
LIST = json.loads((DATA / "atlas.json").read_text(encoding="utf-8"))
CHAINS = [c for family in LIST["fam"] for c in family["c"]]
BY_LAND = {"lnd", "pip"}


def load(chain):
    return json.loads((DATA / f"{chain}.json").read_text(encoding="utf-8"))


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


def test_the_site_copies_the_atlas_and_links_to_it(tmp_path):
    out = tmp_path / "site"
    run.main(["--prices-file", str(FIXTURE), "--out", str(out), "--no-history"])
    assert (out / "atlas" / "index.html").read_bytes() == (ATLAS / "index.html").read_bytes()
    assert {p.name for p in (out / "atlas" / "data").iterdir()} == {p.name for p in DATA.iterdir()}
    for name in ("index.html", "energy.html", "bulk.html", "freight.html", "balance.html", "ideas.html"):
        html = (out / name).read_text(encoding="utf-8")
        assert '<a href="atlas/index.html">Atlas</a>' in html, name
        for chain in re.findall(r'href="atlas/index\.html#([a-z]+)"', html):
            assert chain in CHAINS, (name, chain)


def test_the_site_still_builds_without_the_atlas(tmp_path, monkeypatch):
    monkeypatch.setattr(run.report, "ATLAS", tmp_path / "nothing")
    out = tmp_path / "site"
    run.main(["--prices-file", str(FIXTURE), "--out", str(out), "--no-history"])
    assert not (out / "atlas").exists() and "atlas/index.html" not in (out / "index.html").read_text(encoding="utf-8")


@pytest.mark.parametrize("chain", CHAINS)
def test_every_route_can_be_drawn(chain):
    data = load(chain)
    stages = {s["k"] for s in data["page"]["st"]}
    lanes = len(data["sea"]["c"])
    ids = [r["id"] for r in data["routes"]]
    assert len(ids) == len(set(ids))
    for r in data["routes"]:
        assert r["s"] in stages, r["id"]
        assert r["p"] and all(1 <= abs(i) <= lanes for i in r["p"] + r.get("p2", [])), r["id"]
        assert r["kt"] > 0 or r.get("b"), r["id"]                      # a benchmark route has a rate and no tonnage
        assert (r["nm"] > 0) != bool(r.get("land")), r["id"]
        assert bool(r.get("land")) <= (r["g"] in BY_LAND), r["id"]
        for port in r["lp"] + r["dp"]:
            assert -180 <= port[1] <= 180 and -80 <= port[2] <= 85, (r["id"], port)
        if chain != "freight":
            assert r["ev"] in ("doc", "est") and len(r["why"]) == 2, r["id"]
            assert all(url.startswith("http") for _, _, url in r["src"]), r["id"]


@pytest.mark.parametrize("chain", CHAINS)
def test_the_events_point_to_routes_and_sources(chain):
    data = load(chain)
    ids = {r["id"] for r in data["routes"]}
    for n in data["news"]:
        assert set(n["r"]) <= ids, n["id"]
        assert n["src"] and n["d"].startswith("2026"), n["id"]


def test_every_mine_and_plant_has_a_place_a_number_and_a_source():
    book = json.loads((DATA / "sites.json").read_text(encoding="utf-8"))
    kinds, count = {"mine", "field", "plant", "lng_in", "lng_out"}, len(book["words"])
    assert set(book["sites"]) == set(CHAINS) - {"freight"}
    for chain, sites in book["sites"].items():
        stages = {s["k"] for s in load(chain)["page"]["st"]}
        ids = [s["i"] for s in sites]
        assert len(ids) == len(set(ids)) and all(re.fullmatch(r"[a-z0-9-]+", i) for i in ids), chain
        for s in sites:
            assert s["k"] in kinds and s["s"] and set(s["s"]) <= stages, s["i"]
            assert -180 <= s["x"] <= 180 and -60 <= s["y"] <= 80 and re.fullmatch(r"[A-Z]{2}", s["c"]), s["i"]
            assert s["q"] >= 0 and 0 <= s["z"] <= 1 and 0 <= s.get("w", 0) < 0.5, s["i"]
            assert max(s["nm"], s["un"], s.get("wn", 0)) < count, s["i"]
            assert s["src"] and all(url.startswith("http") for _, _, url in s["src"]), s["i"]
            for text in words([s["n"], s.get("op", ""), s.get("t", "")]):
                assert not re.search(r"[:;—–]", text), text


@pytest.mark.parametrize("chain", [c for c in CHAINS if c != "alloys"])
def test_no_trade_is_larger_than_what_the_world_makes(chain):
    shares = [(r["id"], r["w"]) for r in load(chain)["routes"] if r.get("w") is not None]
    assert shares and all(0 <= w < 0.6 for _, w in shares), max(shares, key=lambda x: x[1])


def test_the_index_matches_the_routes():
    rows = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    known = {(c, r["id"]) for c in CHAINS if c != "freight" for r in load(c)["routes"]}
    assert rows and {(r[0], r[1]) for r in rows} <= known


def test_the_freight_page_prices_the_routes_it_lists():
    market, freight = json.loads((DATA / "market.json").read_text(encoding="utf-8")), load("freight")
    priced = [r for r in freight["routes"] if "m" in r]
    assert len(priced) > 150
    for r in priced:
        assert r["m"] in market["ship"] and r["h"] in market["hire"], r["id"]
    for r in freight["routes"]:
        if r.get("b") and r["b"]["v"] is not None:
            assert r["b"]["u"] and r["b"]["d"].startswith("2026-12"), r["id"]


@pytest.mark.parametrize("chain", CHAINS)
def test_the_atlas_keeps_to_the_punctuation_of_the_site(chain):
    data = load(chain)
    texts = [t for part in (data["page"], data["news"]) for t in words(part)]
    texts += [t for r in data["routes"] for key in ("why", "note") for t in r.get(key, [])]
    for text in texts:
        assert not re.search(r"[;—–]", text), text
        assert ":" not in re.sub(r"\d{1,2}:\d{2}", "", text), text


def test_no_licensed_feed_is_named_as_a_source():
    for path in ATLAS.rglob("*"):
        if path.is_file():
            assert "LSEG" not in path.read_text(encoding="utf-8"), path.name
