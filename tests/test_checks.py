"""Old facts and dead links. The web is a dict, so no real site is ever asked."""

import json
import socket
import threading
from datetime import date, timedelta

import pytest
import requests

from arb import checks

DAY = date(2027, 1, 4)         # a Monday
WEEK = [DAY + timedelta(days=i) for i in range(7)]
PAGE, STRIKES = "https://paper.example/news/zinc", "https://paper.example/news/strikes"           # asked on Monday and on Saturday
HOME = "https://paper.example/"
BALTIC = "https://www.balticexchange.com/en/data-services.html"
MANY = [f"https://paper.example/{i}" for i in range(500)]


class Reply:
    """An answer without a body, so that a test fails when somebody reads it."""

    def __init__(self, status, url):
        self.status_code, self.url, self.closed = status, url, False

    def close(self):
        self.closed = True


class Web:
    """A session that answers from {page: answer}. An answer is a status, the address the page leads to, or an error. Any other page is there."""

    def __init__(self, pages=(), heads=()):
        self.pages, self.heads, self.asked, self.replies = dict(pages), dict(heads), [], []

    def _answer(self, method, url, answer, options):
        self.asked.append((method, url, options))
        if isinstance(answer, Exception):
            raise answer
        self.replies.append(Reply(answer, url) if isinstance(answer, int) else Reply(200, answer))
        return self.replies[-1]

    def head(self, url, **options):
        return self._answer("HEAD", url, self.heads.get(url, self.pages.get(url, 200)), options)

    def get(self, url, **options):
        return self._answer("GET", url, self.pages.get(url, 200), options)

    def urls(self):
        return [url for method, url, _ in self.asked if method == "HEAD"]


@pytest.fixture(autouse=True)
def pauses(monkeypatch):
    """Nobody waits here. The pauses that were asked for are kept instead."""
    asked = []
    monkeypatch.setattr(checks.time, "sleep", asked.append)
    return asked


@pytest.fixture
def root(tmp_path):
    """A small site. The fact and the map cite the same page, and the map cites it twice."""
    files = {
        "data/balance.json": dict(markets=[dict(id="lithium", facts=dict(Supply=[dict(text="Old.", source="Paper, Feb 2026", url=PAGE)]))]),
        "data/news.json": dict(events=[dict(id="iran-strikes", url=STRIKES)]),
        "web/data/copper.json": dict(routes=[dict(src=[["Paper", 2026, PAGE], ["Baltic", 2026, BALTIC]])], news=[dict(src=[["Paper", 2026, PAGE]])],
                                     page=dict(html='<a href="https://paper.example/inside">http</a>')),
    }
    for name, data in files.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(json.dumps(data), encoding="utf-8")
    return tmp_path


# ---- the facts

@pytest.mark.parametrize("source, printed", [
    ("EIA via OilPrice.com, 30 Dec 2026", date(2026, 12, 30)),
    ("Signal Ocean via AJOT, Dec 2026", date(2026, 12, 31)),
    ("IMO, Feb 2028", date(2028, 2, 29)),
    ("Report of 3 Mar 2026, read again on 9 Nov 2026", date(2026, 11, 9)),
    ("Paper, 31 Nov 2026", date(2026, 11, 30)),                          # a slip of the pen must not stop the night
    ("Copper Market 2026", None),
    ("", None),
])
def test_a_source_gives_the_last_date_it_prints(source, printed):
    assert checks.date(source) == printed


def test_a_fact_is_old_after_sixty_days_and_the_oldest_comes_first():
    sources = ["Paper, 5 Nov 2026", "Paper, 4 Nov 2026", "Paper, Feb 2026", "Paper"]           # 60, 61 and 310 days, and no date at all
    facts = [dict(text=f"Fact {i}", source=s, url=f"{HOME}{i}") for i, s in enumerate(sources)]
    rows = checks.ages(dict(markets=[dict(id="lithium", facts=dict(Supply=facts))]), DAY)
    assert [(r["text"], r["days"]) for r in rows] == [("Fact 2", 310), ("Fact 1", 61)]
    assert rows[1] == dict(market="lithium", head="Supply", text="Fact 1", source="Paper, 4 Nov 2026", url=f"{HOME}1", days=61)


# ---- the links of a night

def test_a_link_knows_every_place_that_cites_it(root):
    assert checks.links(root) == {PAGE: ["balance lithium", "map copper"], STRIKES: ["news iran-strikes"], BALTIC: ["map copper"]}


def test_seven_nights_ask_every_link_exactly_once():
    nights = [checks.due(MANY, {}, day) for day in WEEK]
    assert sorted(sum(nights, [])) == sorted(MANY) and all(40 < len(night) < 110 for night in nights)
    assert [[day for day in WEEK if checks.due([url], {}, day)] for url in (PAGE, STRIKES)] == [[WEEK[0]], [WEEK[5]]]      # in every run of Python, unlike hash()


def test_a_link_seen_gone_is_asked_every_night_as_long_as_it_is_cited():
    assert all(PAGE in checks.due([PAGE, *MANY], {PAGE: {}}, day) for day in WEEK)
    assert not any(checks.due([], {PAGE: {}}, day) for day in WEEK)


# ---- one link

LOST = requests.ConnectionError("Failed to resolve 'paper.example' ([Errno -2] Name or service not known)")


@pytest.mark.parametrize("head, get, wanted", [
    (200, 404, "ok"),                                                    # a good HEAD is enough
    (403, 200, "ok"), (404, 200, "ok"), (405, 200, "ok"), (requests.ConnectionError("Remote end closed connection"), 200, "ok"),
    (404, 404, "gone"), (405, 410, "gone"), (LOST, LOST, "gone"),
    (404, 401, "unknown"), (404, 403, "unknown"), (404, 429, "unknown"), (404, 500, "unknown"), (404, 503, "unknown"), (404, 202, "unknown"),
    (404, requests.Timeout("timed out"), "unknown"), (404, requests.exceptions.SSLError("certificate has expired"), "unknown"),
    (404, requests.ConnectionError("Connection refused"), "unknown"), (404, ValueError("Failed to resolve"), "unknown"),
])
def test_only_a_plain_answer_to_a_get_says_that_a_page_is_gone(head, get, wanted):
    assert checks.probe(PAGE, Web({PAGE: get}, {PAGE: head})) == wanted


@pytest.mark.parametrize("url, end, wanted", [
    (PAGE, HOME, "gone"), (PAGE, "https://www.paper.example", "gone"), (f"{HOME}?p=36516", HOME, "gone"),
    (PAGE, f"{HOME}2027/zinc", "ok"), (PAGE, f"{HOME}?p=36516", "ok"),   # WordPress writes its pages this way
    ("https://paper.example", HOME, "ok"),
])
def test_a_page_that_leads_to_the_home_page_is_gone(url, end, wanted):
    assert checks.probe(url, Web({url: end})) == wanted


@pytest.mark.parametrize("code, words, wanted", [
    (-2, "Name or service not known", "gone"),
    (-3, "Temporary failure in name resolution", "unknown"),             # the name server of the machine is down
])
def test_a_host_is_gone_only_when_its_name_no_longer_exists(monkeypatch, code, words, wanted):
    def lookup(*args, **kwargs):
        raise socket.gaierror(code, words)
    monkeypatch.setattr(socket, "getaddrinfo", lookup)                   # the real library, so that a change of its words is seen
    session = requests.Session()
    session.trust_env = False
    assert checks.probe(PAGE, session) == wanted


def test_a_site_is_asked_gently_by_a_robot_that_says_its_name(pauses):
    web = Web({PAGE: 403})
    checks.probe(PAGE, web)
    same = dict(allow_redirects=True, timeout=12, headers={"User-Agent": checks.AGENT})
    assert web.asked == [("HEAD", PAGE, dict(same, stream=False)), ("GET", PAGE, dict(same, stream=True))]
    assert pauses == [1, 1] and all(r.closed for r in web.replies)
    assert checks.AGENT == "commodity-arb-monitor link check (+https://github.com/alanlegourrierec/commodity-arb-monitor)"


def test_the_baltic_exchange_is_never_asked():
    web, urls = Web(), [BALTIC, "https://balticexchange.com/", "https://WWW.BalticExchange.com/x"]
    assert not any(checks.due(urls, dict.fromkeys(urls), day) for day in WEEK)
    assert checks.check(urls, {}, DAY, web) == {} and web.asked == []
    assert checks.probe("https://notbalticexchange.com/x", web) == "ok"


# ---- from one night to the next

def test_a_link_is_dead_after_three_different_nights():
    web, bad, seen = Web({PAGE: 404}), {}, []
    for day in (WEEK[0], WEEK[0], WEEK[1], WEEK[3]):                     # the second run of a day adds nothing
        bad = checks.check([PAGE], bad, day, web)
        seen.append((bad[PAGE]["nights"], checks.dead(bad)))
    assert seen == [(1, []), (1, []), (2, []), (3, [PAGE])]
    assert bad == {PAGE: dict(since="2027-01-04", last="2027-01-07", nights=3)}
    assert checks.dead({u: dict(nights=n) for u, n in (("b", 3), ("c", 2), ("a", 9))}) == ["a", "b"]


def test_an_unclear_answer_changes_nothing_and_a_good_one_forgets_the_link():
    bad = {PAGE: dict(since="2027-01-01", last="2027-01-02", nights=2)}
    assert checks.check([PAGE], bad, DAY, Web({PAGE: 503})) == bad
    assert checks.check([PAGE], bad, DAY, Web({PAGE: 200})) == {}
    assert checks.check([PAGE], {}, DAY, Web({PAGE: 503})) == {}


def test_a_link_that_is_no_longer_cited_is_dropped():
    assert checks.check([], {PAGE: dict(since="2027-01-01", last="2027-01-02", nights=2)}, DAY, Web()) == {}


# ---- the budget and the threads

def test_the_budget_leaves_the_rest_for_another_night(monkeypatch):
    clock = [0]

    class Slow(Web):
        def head(self, url, **options):
            clock[0] += 60
            return super().head(url, **options)

    monkeypatch.setattr(checks.time, "monotonic", lambda: clock[0])
    bad, nights = {MANY[7]: dict(since="2027-01-01", last="2027-01-01", nights=1)}, []
    for day in WEEK[:2]:
        web, seen = Slow(), {}
        checks.check(MANY[:20], bad, day, web, seen=seen)
        assert len(web.urls()) == len(seen) == 4 and web.urls()[0] == MANY[7]                  # what looks gone is asked first
        nights.append(set(web.urls()[1:]))
    assert nights[0] != nights[1]                                        # and the rest is not always left to the same ones


def test_the_site_with_the_most_links_starts_first(monkeypatch):
    monkeypatch.setattr(checks, "HOSTS", 1)
    web = Web()
    checks.check([f"https://{host}.example/" for host in "abcdef"] + MANY[:3], {}, DAY, web)
    assert sorted(web.urls()[:3]) == MANY[:3]


def test_a_site_that_hangs_does_not_hold_the_night():
    free = threading.Event()

    class Stuck(Web):
        def head(self, url, **options):
            free.wait(10)
            return super().head(url, **options)

    web = Stuck()
    checks.check([PAGE], {}, DAY, web, budget=.1)
    waited = bool(web.asked)
    free.set()
    for thread in threading.enumerate():                                 # its last pause must not be counted by the next test
        if thread.name.startswith("ThreadPool"):
            thread.join(10)
    assert not waited


def test_eight_hosts_at_once_and_one_request_at_a_time_for_each(pauses):
    class Busy(Web):
        live, most, twice, lock, eight = [], 0, False, threading.Lock(), threading.Event()

        def head(self, url, **options):
            host = url.split("/")[2].removeprefix("www.")
            with self.lock:
                self.twice |= host in self.live
                self.live.append(host)
                self.most = max(self.most, len(self.live))
                if self.most >= 8:
                    self.eight.set()
            self.eight.wait(10)                                          # the first ones stay until the eighth is there
            self.eight.set()
            threading.Event().wait(.01)                                  # and then long enough for a ninth to come in
            with self.lock:
                self.live.remove(host)
            return super().head(url, **options)

    web = Busy()
    checks.check([f"https://{www}{host}.example/{i}" for host in "abcdefghijkl" for www in ("", "www.") for i in range(2)], {}, DAY, web)
    assert web.most == 8 and not web.twice and pauses == [1] * 48


# ---- the run

def test_three_nights_of_the_whole_site(root, monkeypatch):
    web = Web({PAGE: 404})
    monkeypatch.setattr(checks.requests, "Session", lambda: web)         # the session that the run opens by itself
    first, second, third = (checks.run(root, day) for day in WEEK[:3])
    assert [(r["watch"], r["tested"], r["dead"]) for r in (first, second)] == [(1, 1, []), (1, 1, [])]
    assert third == dict(old=[dict(market="lithium", head="Supply", text="Old.", source="Paper, Feb 2026", url=PAGE, days=312)],
                         dead=[dict(url=PAGE, where=["balance lithium", "map copper"], since="2027-01-04")], watch=0, tested=1)
    text = (root / "data" / "links.json").read_text(encoding="utf-8")
    assert text == json.dumps(dict(bad={PAGE: dict(last="2027-01-06", nights=3, since="2027-01-04")}, read="2027-01-06"), indent=1) + "\n"


def test_the_nights_without_a_run_are_made_up_for(root):
    (root / "web" / "data" / "copper.json").write_text(json.dumps(MANY), encoding="utf-8")
    cited = list(checks.links(root))
    for day, nights in ((date(2027, 1, 1), 1), (DAY, 3), (WEEK[1], 1), (date(2027, 2, 1), 7)):            # a Friday, the Monday after it, and a long stop
        web = Web()
        assert checks.run(root, day, web)["tested"] == len(web.urls())
        assert sorted(web.urls()) == sorted({u for i in range(nights) for u in checks.due(cited, {}, day - timedelta(days=i))})


@pytest.mark.parametrize("text", ["", "{", "[]", "null", '{"read": "2027-01-03", "bad": {"https://paper.example/news/zinc": 3}}', '{"read": "soon", "bad": {}}'])
def test_a_broken_file_is_an_empty_start(root, text):
    (root / "data" / "links.json").write_text(text, encoding="utf-8")
    assert checks.run(root, DAY, Web({PAGE: 404}))["watch"] == 1
    assert json.loads((root / "data" / "links.json").read_text(encoding="utf-8"))["bad"][PAGE]["nights"] == 1


def test_the_run_never_raises(root, tmp_path_factory):
    assert checks.run(tmp_path_factory.mktemp("empty"), DAY, Web()) == dict(old=[], dead=[], watch=0, tested=0)
    assert checks.run(root, DAY, "not a session")["tested"] == 0
    (root / "data" / "news.json").write_text("{", encoding="utf-8")
    left = checks.run(root, DAY, Web())
    assert [f["text"] for f in left["old"]] == ["Old."] and left["dead"] == []
