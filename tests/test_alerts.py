import json
from datetime import date, datetime, timezone

import pytest

from arb import alerts
from run import WEB

DAY = date(2027, 1, 1)


@pytest.fixture(scope="module")
def book():
    return alerts.places(WEB / "data")


def quake(mag, x, y, deep=10, day=(2026, 12, 20), alert=None, key="us1"):
    when = int(datetime(*day, 6, tzinfo=timezone.utc).timestamp() * 1000)
    return {"type": "Feature", "id": key, "properties": {"mag": mag, "place": "somewhere", "time": when, "url": f"https://earthquake.usgs.gov/earthquakes/eventpage/{key}", "alert": alert, "type": "earthquake"}, "geometry": {"type": "Point", "coordinates": [x, y, deep]}}


def rss(kind, level, x, y, day="Sun, 27 Dec 2026 00:00:00 GMT", wind=150, name="NADIA-26", key=1001310):
    return f"""<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0" xmlns:geo="http://www.w3.org/2003/01/geo/wgs84_pos#" xmlns:gdacs="http://www.gdacs.org"><channel><title>GDACS</title>
<item><title>{level} alert</title><link>https://www.gdacs.org/report.aspx?eventtype={kind}&amp;eventid={key}</link>
<gdacs:fromdate>{day}</gdacs:fromdate><gdacs:todate>{day}</gdacs:todate>
<geo:Point><geo:lat>{y}</geo:lat><geo:long>{x}</geo:long></geo:Point>
<gdacs:eventtype>{kind}</gdacs:eventtype><gdacs:alertlevel>{level}</gdacs:alertlevel><gdacs:eventid>{key}</gdacs:eventid><gdacs:eventname>{name}</gdacs:eventname>
<gdacs:severity unit="km/h" value="{wind}">wind</gdacs:severity><gdacs:country>Australia</gdacs:country></item></channel></rss>""".encode()


def people(**names):
    rows = []
    for iso, (key, name, start) in names.items():
        rows.append({"iso": {"value": iso}, "role": {"value": "gov"}, "p": {"value": f"http://www.wikidata.org/entity/{key}"}, "en": {"value": name}, "fr": {"value": name}, "start": {"value": f"{start}T00:00:00Z"}})
    return {"results": {"bindings": rows}}


def good(text):
    return not any(c in text for c in ":;—–()") and "  " not in text


def test_the_places_of_the_map_are_read(book):
    assert len(book) > 1000 and {p["ch"] for p in book} >= {"oil", "copper", "nickel", "lithium"}
    assert all(len(p["n"]) == 2 and p["at"] and p["tok"] for p in book)
    assert any(len(p["at"]) > 20 for p in book)                        # a pipeline is a line, not a point


def test_a_strong_earthquake_near_a_mine_is_told_in_both_languages(book):
    rows = alerts.quakes({"features": [quake(6.4, -69.1, -24.4, alert="yellow")]}, book, DAY)
    assert len(rows) == 1
    r = rows[0]
    assert r["c"] == "CL" and "copper" in r["ch"] and r["push"][0][:2] == ["copper", "0"]
    assert r["t"] == ["Earthquake of magnitude 6.4 near Escondida", "Séisme de magnitude 6,4 près d’Escondida"]
    assert "some damage" in r["x"][0] and "quelques dégâts" in r["x"][1] and all(good(t) for t in r["t"] + r["x"])


def test_an_earthquake_far_from_everything_or_too_old_is_left_out(book):
    far, old, light = quake(7.4, -140, -50), quake(6.4, -69.1, -24.4, day=(2026, 11, 20)), quake(4.6, -70.3, -24.2)
    assert alerts.quakes({"features": [far, old, light]}, book, DAY) == []


def test_a_deep_earthquake_reaches_less_far(book):
    shallow, deep = (alerts.quakes({"features": [quake(6.0, -69.1, -25.3, deep=d)]}, book, DAY) for d in (20, 200))
    assert shallow and len(deep) <= len(shallow)
    assert not deep or deep[0]["x"][0] != shallow[0]["x"][0]


def test_only_a_serious_one_goes_on_the_maps_of_the_raw_materials(book):
    small, strong = (alerts.quakes({"features": [quake(m, -69.1, -24.3)]}, book, DAY)[0] for m in (5.2, 6.8))
    assert small["ch"] == [] and strong["ch"]


def test_a_cyclone_near_port_hedland(book):
    rows = alerts.storms(rss("TC", "Green", 118.6, -19.6), book, DAY)
    assert rows[0]["t"][0].startswith("Cyclone Nadia near ") and rows[0]["c"] == "AU" and "150 km an hour" in rows[0]["x"][0]
    assert all(good(t) for t in rows[0]["t"] + rows[0]["x"])
    assert alerts.storms(rss("TC", "Green", 118.6, -19.6, wind=80), book, DAY) == []        # too weak
    assert alerts.storms(rss("FL", "Green", 118.6, -19.6), book, DAY) == []
    assert alerts.storms(rss("FL", "Orange", 118.6, -20.3), book, DAY)[0]["t"][1].startswith("Inondations près ")
    assert alerts.storms(rss("TC", "Red", 118.6, -19.6, day="not a date"), book, DAY) == []


def test_a_drought_is_told_for_the_canal_and_the_mines_but_not_for_a_seaport(book):
    r = alerts.storms(rss("DR", "Orange", -79.55, 9.16, name=""), book, DAY)[0]
    assert r["t"] == ["Drought near the Panama Canal", "Sécheresse près du canal de Panama"] and r["c"] == "PA" and r["ch"][0] == "freight"
    assert "which runs on fresh water" in r["x"][0] and "du canal de Panama, qui vit d’eau douce" in r["x"][1] and r["push"][0][2] == ["water may run short", "l’eau peut manquer"]
    ports = [p for p in book if p["kind"] == "port" and not alerts.around(*p["at"][0], 200, [q for q in book if q["kind"] in ("site", "canal")])]
    assert ports and alerts.storms(rss("DR", "Orange", *ports[0]["at"][0], name=""), book, DAY) == []


def test_french_names_take_the_right_little_word():
    assert [alerts.near(n) for n in ("Escondida", "Kiruna", "mouillage de Taboneo", "île de Das", "baie de Saldanha", "El Teniente", "Habshan", "Port Hedland", "l’oléoduc Kirkouk à Ceyhan", "le réseau de la Baltique")] == [
        "d’Escondida", "de Kiruna", "du mouillage de Taboneo", "de l’île de Das", "de la baie de Saldanha", "d’El Teniente", "de Habshan", "de Port Hedland", "de l’oléoduc Kirkouk à Ceyhan", "du réseau de la Baltique"]


def test_a_pipeline_has_its_article():
    assert alerts.line(["Kirkuk to Ceyhan", "Kirkouk à Ceyhan"]) == ("the Kirkuk to Ceyhan pipeline", "l’oléoduc Kirkouk à Ceyhan")
    assert alerts.line(["Trans Alaska Pipeline System", "Oléoduc trans-Alaska"]) == ("the Trans Alaska Pipeline System", "l’oléoduc trans-Alaska")


def test_a_new_leader_is_told_from_the_second_night():
    first, second = alerts.leaders(people(CL=("Q1", "Ann Old", "2022-03-11"), FR=("Q3", "Same", "2017-05-14"))), alerts.leaders(people(CL=("Q2", "Bob New", "2026-12-30"), FR=("Q3", "Same", "2017-05-14")))
    assert alerts.changes(None, first, [], DAY) == []
    told = alerts.changes(first, second, [], DAY)
    assert [(c["c"], c["n"][0], c["was"][0], c["d"]) for c in told] == [("CL", "Bob New", "Ann Old", "2026-12-30")]
    assert alerts.changes(second, second, told, DAY) == told                                # it stays told


def test_a_leader_that_the_page_already_names_is_not_told_twice():
    who = json.loads((WEB / "data" / "countries.json").read_text(encoding="utf-8"))["c"]["CL"]["who"]["n"]
    change = dict(c="CL", role="gov", q="Q2", was=["X", "X"], d="2027-02-01", seen="2027-02-02")
    later = date(2027, 2, 3)
    assert alerts.page({"changes": [dict(change, n=[who, who])]}, WEB / "data", later)[1] == []
    assert alerts.page({"changes": [dict(change, n=["Zed Nobody", "Zed Nobody"])]}, WEB / "data", later)[1][0]["n"][0] == "Zed Nobody"


def test_a_feed_that_fails_keeps_what_was_known(tmp_path):
    def down(url, **_):
        raise ConnectionError("no route")
    path = tmp_path / "alerts.json"
    path.write_text(json.dumps({"quakes": [dict(id="a", d="2026-12-30")], "leaders": {"CL": {}}}), encoding="utf-8")
    assert alerts.update(path, WEB / "data", DAY, get=down)["quakes"] == [dict(id="a", d="2026-12-30")]
    assert alerts.load(tmp_path / "none.json") == {}
