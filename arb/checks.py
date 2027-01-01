"""Facts that have aged and links that are dead, for the person who reads the site again once a week.

A wrong alarm costs more than a late one, so only a plain answer counts, and a link is dead after three nights of it.
"""

import json
import logging
import re
import time
import zlib
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import datetime, timedelta
from pathlib import Path

import requests

log = logging.getLogger(__name__)

AGENT = "commodity-arb-monitor link check (+https://github.com/alanlegourrierec/commodity-arb-monitor)"
SKIP = ("balticexchange.com",)             # never asked, nor its sub-domains, because its terms refuse robots
OLD, NIGHTS, HOSTS = 60, 3, 8              # days before a fact is old, nights before a link is dead, hosts asked at the same time
PAUSE, PATIENCE, BUDGET = 1, 12, 240       # seconds between two requests to a host, for one request, for the whole night
DATED = re.compile(r"\b(?:(\d\d?) )?((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) 20\d\d)\b")
SITE = re.compile(r"https?://(?:www\.)?([^/?#]+)/?(?:#.*)?")       # a full match is a home page, which /?p=36516 is not
NO_NAME = re.compile(r"(NameResolutionError|Failed to resolve|Name or service not known)(?!.*Temporary failure)")     # unless the name server is down


def date(source):
    """The last date printed in a source, or None. A month alone counts as its last day, so that no fact looks older than it is."""
    if found := DATED.findall(source):
        first = datetime.strptime(found[-1][1], "%b %Y").date()
        last = (first + timedelta(days=31)).replace(day=1) - timedelta(days=1)
        return min(first + timedelta(days=int(found[-1][0] or 31) - 1), last)


def ages(balance, day):
    """The facts older than OLD on that day, the oldest first."""
    rows = [dict(market=m["id"], head=head, text=f["text"], source=f["source"], url=f["url"], days=(day - printed).days)
            for m in balance["markets"] for head, facts in m["facts"].items() for f in facts if (printed := date(f["source"]))]
    return sorted((r for r in rows if r["days"] > OLD), key=lambda r: -r["days"])


def links(root):
    """{url: [every place that cites it]}."""
    read, data, out = lambda path: json.loads(path.read_text(encoding="utf-8")), Path(root) / "data", {}
    parts = [(f"balance {m['id']}", m) for m in read(data / "balance.json")["markets"]]
    parts += [(f"news {e['id']}", e) for e in read(data / "news.json")["events"]]
    parts += [(f"map {p.stem}", read(p)) for p in sorted((Path(root) / "web" / "data").glob("*.json"))]
    for where, *inside in parts:
        for x in inside:                       # the list grows while it is read, down to the last string
            inside += x.values() if isinstance(x, dict) else x if isinstance(x, list) else []
        for url in dict.fromkeys(x for x in inside if isinstance(x, str) and x.startswith("http")):
            out.setdefault(url, []).append(where)
    return out


def _host(url):
    """The host to ask, the same with or without www, or None when there is none or when it is in SKIP."""
    m = SITE.match(url.lower())
    return m[1] if m and not f".{m[1]}".endswith(tuple(f".{s}" for s in SKIP)) else None


def due(urls, bad, day):
    """The links of one night, a seventh of them, always on the same weekday, and all those already seen gone."""
    return [u for u in urls if _host(u) and (u in bad or zlib.crc32(u.encode()) % 7 == day.weekday())]


def probe(url, session):
    """Whether a page is "ok", "gone" or "unknown". Many sites refuse a HEAD, so it is only believed when the page is there."""
    answer = "unknown"
    for ask, stream in ((session.head, False), (session.get, True)) if _host(url) else ():
        try:
            r = ask(url, allow_redirects=True, stream=stream, timeout=PATIENCE, headers={"User-Agent": AGENT})
            r.close()                          # the body is never read
            lost = SITE.fullmatch(r.url) and not SITE.fullmatch(url)           # a page that was removed often leads to the home page
            answer = {200: "gone" if lost else "ok", 404: "gone", 410: "gone"}.get(r.status_code, "unknown")
        except Exception as exc:               # a timeout or a bad certificate says nothing about the page
            answer = "gone" if isinstance(exc, requests.ConnectionError) and NO_NAME.search(str(exc)) else "unknown"
        time.sleep(PAUSE)
        if answer == "ok":
            break
    return answer


def check(urls, bad, day, session, budget=BUDGET, seen=None):
    """`bad` after one more night. `urls` come from due(), so a link of `bad` that is not there is no longer cited. `seen` gets the answers."""
    def visit(pages):
        for url in pages:
            if time.monotonic() < end:
                seen[url] = probe(url, session)

    seen, by_host, out, today, end = {} if seen is None else seen, {}, {}, day.isoformat(), time.monotonic() + budget
    # the links seen gone come first and the others change order every night, so that the budget does not always leave the same ones
    for url in sorted(urls, key=lambda u: (u not in bad, zlib.crc32(f"{today}{u}".encode()))):
        by_host.setdefault(_host(url), []).append(url)
    pool = ThreadPoolExecutor(HOSTS)           # the longest lists start first, because one site has nearly a fifth of the links
    wait([pool.submit(visit, pages) for pages in sorted(by_host.values(), key=len, reverse=True)], timeout=budget)
    pool.shutdown(wait=False, cancel_futures=True)                 # a site that hangs is not waited for
    for url in urls:
        old, answer = bad.get(url, dict(since=today, last="", nights=0)), seen.get(url)
        if answer == "gone" and old["last"] < today:
            old = dict(old, last=today, nights=old["nights"] + 1)
        if old["nights"] and answer != "ok":
            out[url] = old
    return out


def dead(bad):
    """The links seen gone on enough different nights."""
    return sorted(u for u, b in bad.items() if b["nights"] >= NIGHTS)


def run(root, day, session=None, ask=True):
    """What a person has to look at, and data/links.json brought up to date. It never raises, and an error leaves what was found before it.

    With ask=False no site is asked and the file stays as it is.
    """
    data, out, seen = Path(root) / "data", dict(old=[], dead=[], watch=0, tested=0), {}
    try:
        kept = json.loads((data / "links.json").read_text(encoding="utf-8"))
        last, bad = datetime.fromisoformat(kept["read"]).date(), {u: {k: b[k] for k in ("since", "last", "nights")} for u, b in kept["bad"].items()}
    except Exception:                          # missing or broken, so an empty start
        last, bad = day, {}
    try:
        out["old"] = ages(json.loads((data / "balance.json").read_text(encoding="utf-8")), day)
        # nothing is built at the weekend and a night can fail, so the links of the nights without a run are asked too
        where, nights = links(root), [day - timedelta(days=i) for i in range(min(7, max(1, (day - last).days)))]
        if ask:
            bad = check({u for n in nights for u in due(where, bad, n)}, bad, day, requests.Session() if session is None else session, seen=seen)
        bad = {u: b for u, b in bad.items() if u in where}
        out.update(dead=[dict(url=u, where=where[u], since=bad[u]["since"]) for u in dead(bad)], watch=len(bad) - len(dead(bad)), tested=len(seen))
        if ask:
            (data / "links.json").write_text(json.dumps(dict(read=day.isoformat(), bad=bad), indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    except Exception as exc:                   # the prices of the day matter more than this check
        log.warning("the check of the facts and links stopped: %r", exc)
    return out
