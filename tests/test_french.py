"""The French of the site."""

import json
import re
import shutil
from datetime import date

import pytest

import run
from arb import french
from tests import fakes


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    home = tmp_path_factory.mktemp("home")
    page = run.build(date.fromisoformat(fakes.MARKET["day"]), home / "site", fakes.scanner, fakes.funds, history=fakes.history, data=shutil.copytree(run.DATA, home / "data"), offline=True)
    return home / "site", page


def typed():
    """What a person wrote by hand. It may wait for its French for a few days."""
    return "".join((run.DATA / f).read_text(encoding="utf-8") for f in ("balance.json", "news.json"))


def test_every_text_of_the_code_has_its_french(built):
    out, _ = built
    missing = json.loads((out / "check.json").read_text(encoding="utf-8"))["french"]
    assert [t for t in missing if json.dumps(t, ensure_ascii=False) not in typed()] == []


def test_a_text_that_changes_goes_back_to_english(built):
    _, page = built
    fact = next(f for m in page["balance"]["markets"] for rows in m["facts"].values() for f in rows)
    words, missing = french.of(page, {fact["text"]: "ancien"})
    assert words[fact["text"]] == "ancien"
    page = json.loads(json.dumps(page).replace(json.dumps(fact["text"]), json.dumps("Something new was written")))
    words, missing = french.of(page, {fact["text"]: "ancien"})
    assert "Something new was written" in missing and "ancien" not in words.values()


def test_the_french_keeps_to_plain_punctuation(built):
    out, _ = built
    words = json.loads((out / "fr.json").read_text(encoding="utf-8"))
    assert len(words) > 300
    for en, fr in words.items():
        assert not re.search(r"[;—–]", fr) and ":" not in re.sub(r"\d{1,2}:\d{2}", "", fr), fr
        assert not re.search(r"\bmétal|\bmétaux", fr, re.I) or re.search(r"\bmetal", en, re.I), fr          # a named metal is called by its name


def test_the_numbers_are_the_same_in_both_languages():
    """A figure mistyped in a translation is worse than no translation."""
    english = lambda s: sorted(n.replace(",", "").rstrip(".") for n in re.findall(r"\d[\d,]*(?:\.\d+)?", s))
    frenchman = lambda s: sorted(re.sub(r"\s", "", n).replace(",", ".") for n in re.findall(r"\d{1,3}(?:\s\d{3})+(?:,\d+)?|\d+(?:,\d+)?", s))
    for en, fr in json.loads((run.DATA / "fr.json").read_text(encoding="utf-8")).items():
        assert english(en) == frenchman(fr), (en, fr)
