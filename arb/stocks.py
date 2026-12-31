"""US stocks, production and demand, counted every week by the EIA.

The petroleum report comes out on Wednesday for the week to the previous Friday and the gas storage report on Thursday,
both as open files with no key. The petroleum file gives the week alone, so every week is added to data/us_stocks.csv and
the year before is read from there. The last gas report is kept in data/us_gas.json, so a failed read still leaves a page.
"""

import csv
import io
import json
import logging
from datetime import date, timedelta
from pathlib import Path

import requests

log = logging.getLogger(__name__)

REPORT = "https://ir.eia.gov/wpsr/psw02.2.csv"
STORAGE = "https://ir.eia.gov/ngs/wngsr.json"
SERIES = {                 # key: (code of the EIA, name on the page, unit, stock or flow)
    "crude_stocks": ("WCESTUS1", "Crude stocks", "Mbbl", "stock"),
    "cushing": ("W_EPC0_SAX_YCUOK_MBBL", "Crude stocks in Cushing", "Mbbl", "stock"),
    "spr": ("WCSSTUS1", "Strategic reserve", "Mbbl", "stock"),
    "gasoline_stocks": ("WGTSTUS1", "Gasoline stocks", "Mbbl", "stock"),
    "distillate_stocks": ("WDISTUS1", "Diesel and heating oil stocks", "Mbbl", "stock"),
    "jet_stocks": ("WKJSTUS1", "Jet fuel stocks", "Mbbl", "stock"),
    "crude_production": ("WCRFPUS2", "Crude production", "kb/d", "flow"),
    "crude_imports": ("WCRIMUS2", "Crude imports", "kb/d", "flow"),
    "crude_exports": ("WCREXUS2", "Crude exports", "kb/d", "flow"),
    "refinery_input": ("WCRRIUS2", "Crude used by refineries", "kb/d", "flow"),
    "utilisation": ("WPULEUS3", "Refineries in use", "%", "share"),
    "product_exports": ("WRPEXUS2", "Fuel exports", "kb/d", "flow"),
    "gasoline_supplied": ("WGFUPUS2", "Gasoline demand", "kb/d", "flow"),
    "distillate_supplied": ("WDIUPUS2", "Diesel demand", "kb/d", "flow"),
    "jet_supplied": ("WKJUPUS2", "Jet fuel demand", "kb/d", "flow"),
}
FIELDS = ["week", *SERIES]
KEEP_WEEKS = 120


def read_report(text):
    """(week, {key: value}) of the petroleum file, which has one line a series and a kind of reading."""
    codes = {code: key for key, (code, *_) in SERIES.items()}
    out, week = {}, None
    for row in csv.DictReader(io.StringIO(text)):
        if row["Frequency"] == "Weekly" and row["Sourcekey"] in codes and row["Value"]:
            out[codes[row["Sourcekey"]]] = float(row["Value"])
            week = row["Date"]
    if "crude_stocks" not in out:
        raise ValueError("no crude stocks in the report")
    return week, out


def read_storage(payload):
    """Working gas in the Lower 48 states, in billion cubic feet."""
    series = next(s for s in payload["series"] if "lower 48" in s["name"].lower())
    levels = {d: v for d, v in series["data"]}
    week = payload["current_week"]
    return dict(week=week, value=levels[week], previous=levels.get(payload.get("week_ago")), year_ago=levels.get(payload.get("year_ago")),
                normal=series["calculated"].get("5yr-avg"))


def load(path):
    path = Path(path)
    if not path.exists():
        return {}
    with open(path, newline="", encoding="utf-8") as f:
        return {r["week"]: {k: float(r[k]) for k in SERIES if r.get(k)} for r in csv.DictReader(f)}


def update(path, gas_path, session=None):
    """Add the last week to the file and read the gas report. A report that fails keeps its last reading."""
    if session is None:
        session = requests.Session()
        session.headers["User-Agent"] = "Mozilla/5.0"
    weeks = load(path)

    def get(url):
        r = session.get(url, timeout=30)
        r.raise_for_status()
        return r.content.decode("utf-8-sig")

    try:
        week, values = read_report(get(REPORT))
        weeks[week] = values
        weeks = dict(sorted(weeks.items())[-KEEP_WEEKS:])
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(FIELDS)
            w.writerows([week] + [f"{v[k]:g}" if k in v else "" for k in SERIES] for week, v in weeks.items())
    except (requests.RequestException, ValueError, KeyError) as exc:
        log.warning("EIA petroleum report failed, the last week is kept: %s", exc)
    gas_path = Path(gas_path)
    try:
        gas = read_storage(json.loads(get(STORAGE)))
        gas_path.write_text(json.dumps(gas, indent=1) + "\n", encoding="utf-8")
    except (requests.RequestException, ValueError, KeyError, StopIteration) as exc:
        log.warning("EIA gas report failed, the last one is kept: %s", exc)
        gas = json.loads(gas_path.read_text(encoding="utf-8")) if gas_path.exists() else None
    return weeks, gas


def rows(weeks, gas, keys):
    """Readings for the page, with the change on the week and on the year. Stocks also carry the line of two years."""
    out = []
    last = max(weeks, default=None)
    back = lambda n: weeks.get((date.fromisoformat(last) - timedelta(weeks=n)).isoformat(), {})
    for key in keys:
        if key == "gas_storage" and gas:
            pct = lambda ref: None if not gas.get(ref) else round((gas["value"] / gas[ref] - 1) * 100, 1)
            out.append(dict(k=key, n="Gas in storage", u="bcf", v=gas["value"], week=gas["week"], w=None if gas.get("previous") is None else round(gas["value"] - gas["previous"], 1), y=pct("year_ago"), normal=pct("normal")))
        if key not in SERIES or not last or key not in weeks[last]:
            continue
        _, name, unit, kind = SERIES[key]
        scale = 1000 if unit == "Mbbl" else 1
        now, week_ago = weeks[last][key], back(1).get(key)
        if kind == "flow":                     # flows are noisy from week to week, so four-week averages are compared
            mean = lambda start: [back(n)[key] for n in range(start, start + 4) if key in back(n)]
            a, b = mean(0), mean(52)
            year = round((sum(a) / len(a)) / (sum(b) / len(b)) * 100 - 100, 1) if a and b else None
        else:
            ago = back(52).get(key)
            year = None if not ago else round(now - ago, 1) if kind == "share" else round((now / ago - 1) * 100, 1)
        row = dict(k=key, n=name, u=unit, v=round(now / scale, 1), week=last, w=None if week_ago is None else round((now - week_ago) / scale, 1), y=year)
        if kind == "stock":
            row["line"] = [None if key not in back(n) else round(back(n)[key] / scale, 1) for n in range(103, -1, -1)]
        out.append(row)
    return out
