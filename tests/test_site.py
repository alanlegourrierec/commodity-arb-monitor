"""The whole site, built from the saved feeds."""

import json
import re
import shutil
from datetime import date

import pytest
import requests

import run
from tests import fakes

DAY = date.fromisoformat(fakes.MARKET["day"])
PAGES = {"index.html": "./", "overview.html": "overview.html", "balance.html": "balance.html", "freight.html": "freight.html", "news.html": "news.html"}


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    home = tmp_path_factory.mktemp("home")
    data = shutil.copytree(run.DATA, home / "data")
    page = run.build(DAY, home / "site", fakes.scanner, fakes.funds, history=fakes.history, data=data, offline=True)
    return home / "site", page


def test_the_file_of_the_day_holds_every_number_of_the_pages(built):
    out, page = built
    today = json.loads((out / "today.json").read_text(encoding="utf-8"))
    assert today["day"] == "2026-12-31" and today["session"] == "2026-12-30"
    assert set(today) == {"day", "built", "session", "board", "trades", "ceilings", "paid", "assumed", "rules", "freight", "straits", "balance", "news", "gone", "hazards", "power"}
    assert len(today["trades"]) == 8 and len(today["freight"]["rates"]) == 8 and len(today["balance"]["markets"]) == 20
    assert set(today["freight"]["funds"]) == {"BDRY", "BWET"} and today["straits"][0]["k"] == "hormuz"
    assert (out / "today.json").stat().st_size < 400_000
    ids = {m["id"] for m in today["balance"]["markets"]}
    assert {r["market"] for rows in today["board"].values() for r in rows} <= ids               # every price opens a market


def test_what_a_person_should_read_again_is_listed(built):
    out, page = built
    seen = json.loads((out / "check.json").read_text(encoding="utf-8"))
    assert {"old", "dead", "watch", "tested", "day", "french", "leaders"} == set(seen) and seen["tested"] == 0                  # no site is asked in a test
    facts = [f for m in page["balance"]["markets"] for rows in m["facts"].values() for f in rows]
    assert sorted(f["old"] for f in facts if "old" in f) == sorted(r["days"] for r in seen["old"])


def test_old_facts_and_dead_links_are_marked_on_the_page():
    page = {"balance": {"markets": [{"id": "zinc", "facts": {"supply": [{"text": "a"}, {"text": "b"}]}}, {"id": "lead", "facts": {"supply": [{"text": "a"}]}}]}}
    run.mark(page, dict(old=[dict(market="zinc", text="a", days=90)], dead=[dict(url="https://paper.example/1")]))
    zinc, lead = (m["facts"]["supply"] for m in page["balance"]["markets"])
    assert zinc == [{"text": "a", "old": 90}, {"text": "b"}] and lead == [{"text": "a"}] and page["gone"] == ["https://paper.example/1"]


def test_a_day_without_prices_leaves_the_last_pages_online(tmp_path):
    def down(*a, **k):
        raise requests.ConnectionError("no route")
    with pytest.raises(SystemExit):
        run.build(DAY, tmp_path / "site", down, fakes.funds, history=fakes.history, data=tmp_path, offline=True)
    assert not (tmp_path / "site").exists()


def test_the_site_opens_on_the_map_and_every_page_has_the_same_bar(built):
    out, _ = built
    bars = {}
    for name, here in PAGES.items():
        bar = re.search(r'<nav class="site".*?</nav>', (out / name).read_text(encoding="utf-8"), re.S)[0]
        assert re.findall(r'href="([^"]+)" aria-current="page"', bar) == [here], name
        bars[name] = bar.replace(' aria-current="page"', "")
    assert len(set(bars.values())) == 1
    assert re.findall(r">([^<>]+)</a>", bars["index.html"]) == ["Commodity Arbitrage Monitor", "Map", "Overview", "Supply &amp; demand", "Freight", "News"]
    assert "app.js" in (out / "index.html").read_text(encoding="utf-8")


def test_every_link_between_the_pages_opens(built):
    out, _ = built
    for page in out.glob("*.html"):
        html = page.read_text(encoding="utf-8")
        for link in re.findall(r'(?:href|src)="([^"$#]+)[^"]*"', html):
            if not re.match(r"https?:|data:|/", link):
                assert (out / link.split("?")[0]).exists() or link == "./", (page.name, link)


def test_programs_and_data_carry_one_version(built):
    out, _ = built
    seen = set()
    for page in out.glob("*.html"):
        html = page.read_text(encoding="utf-8")
        files = re.findall(r'(?:src|href)="([\w-]+\.(?:js|css))(\?v=[0-9a-f]{8})?"', html)
        if page.name != "404.html":
            assert files and all(v for _, v in files), page.name
        seen |= {v for _, v in files}
        assert not files or f'data-v="{files[0][1][3:]}"' in html, page.name
    assert len(seen) == 1


def test_the_old_address_of_the_map_still_works(built):
    out, _ = built
    assert "location.replace('../' + location.hash)" in (out / "atlas" / "index.html").read_text(encoding="utf-8")
    assert "/commodity-arb-monitor/" in (out / "404.html").read_text(encoding="utf-8")


def test_no_licensed_feed_and_no_baltic_rate():
    files = [p for folder in ("web", "arb", "data") for p in (run.ROOT / folder).rglob("*") if p.suffix in (".html", ".js", ".json", ".py", ".csv", ".css")]
    assert len(files) > 30
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert "LSEG" not in text and "Refinitiv" not in text, path.name
        assert not re.search(r"Baltic[^\"<]{0,80}\d[\d,]*(?:\.\d+)? ?(?:dollars a day|\$ a day|\$/day|points)", text), path.name       # the size of its reference ships is public, its rates are not


def test_the_texts_of_the_pages_keep_to_plain_punctuation(built):
    _, page = built
    texts = [t.get("note", "") for t in page["trades"] + page["ceilings"]] + [c[0] for t in page["trades"] for c in t["costs"]] + [a[1] for a in page["assumed"]] + [r[0] for r in page["rules"]]
    texts += [e[k] for e in page["news"]["events"] for k in ("t", "x")] + [p["w"] for e in page["news"]["events"] + page["news"]["heads"] for p in e["push"]]
    for text in texts:
        assert not re.search(r"[;—–]", text) and ":" not in re.sub(r"\d{1,2}:\d{2}", "", text), text
