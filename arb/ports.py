"""Ships counted by satellite, from IMF PortWatch, which is free and needs no key.

Two readings. How many ships pass each strait or canal, and how many tonnes load or land in the ports known for one trade,
so that dry bulk leaving the Pilbara reads as iron ore. Both are estimates. A ship that sails with its transponder off is
not seen at all, which matters in the Gulf and for Russia. The weekly totals are kept in data/, so a failed read still
leaves a page.
"""

import json
import logging
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests

log = logging.getLogger(__name__)

LAYERS = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/{}/FeatureServer/0/query"
STRAITS = {                # key on the map: (name, how PortWatch writes it)
    "hormuz": ("Hormuz", "Hormuz"),
    "bab": ("Bab el-Mandeb", "Bab el"),
    "suez": ("Suez", "Suez"),
    "cape": ("Cape of Good Hope", "Good Hope"),
    "panama": ("Panama", "Panama"),
    "malacca": ("Malacca", "Malacca"),
    "bosphorus": ("Bosporus", "Bosporus"),
}
SHIPS = ["n_tanker", "n_dry_bulk", "n_total", "capacity_tanker"]
CALLS = "portcalls_tanker"
MEASURES = {"export_tanker": "Tanker cargo loaded", "export_dry_bulk": "Dry bulk loaded", "import_dry_bulk": "Dry bulk landed", CALLS: "Tanker calls"}
WINDOW_DAYS = 430          # a year back for the comparison, plus the weeks before it for the average
AVERAGE_WEEKS = 4
PAUSES = (5, 30)           # seconds before the second and the third try
BUDGET = 240               # seconds a read may take before it gives up and keeps the last file

GROUPS = {                 # each group sums one field over its ports, which are keyed by their PortWatch id
    "GULF_INSIDE": dict(label="Gulf terminals inside Hormuz", field="export_tanker", dark=True,
                        ports={1091: "Ras Tanura", 526: "Juaymah", 24: "Jubail", 743: "Mina Al Ahmadi", 2479: "Basrah Oil Terminal", 512: "Ruwais", 2237: "Das Island", 2164: "Kharg Island"}),
    "OUTSIDE_HORMUZ": dict(label="Yanbu and Fujairah", field="export_tanker", dark=True, ports={570: "Yanbu", 362: "Fujairah"}),
    "US_GULF": dict(label="US Gulf Coast", field="export_tanker", ports={481: "Houston", 264: "Corpus Christi", 134: "Beaumont", 933: "Port Arthur"}),
    "RUSSIA_WEST": dict(label="Russian Baltic and Black Sea ports", field="export_tanker", dark=True, ports={1020: "Primorsk", 1095: "Ust-Luga", 833: "Novorossiysk"}),
    "LNG_QATAR": dict(label="Ras Laffan", field=CALLS, dark=True, ports={1090: "Ras Laffan"}),
    "COAL_IDN": dict(label="Indonesian coal ports", field="export_dry_bulk",
                     ports={112: "Banjarmasin", 1137: "Samarinda", 2294: "Bunati", 102: "Balikpapan", 1270: "Tanjung Sangata", 2306: "Jetty Coalindo", 875: "Palembang"}),
    "COAL_NEWC": dict(label="Newcastle", field="export_dry_bulk", ports={816: "Newcastle"}),
    "COAL_RB": dict(label="Richards Bay", field="export_dry_bulk", ports={1099: "Richards Bay"}),
    "COAL_COL": dict(label="Colombian coal ports", field="export_dry_bulk", ports={1054: "Puerto Nuevo", 1027: "Puerto Bolivar"}),
    "COAL_USEC": dict(label="US East Coast coal ports", field="export_dry_bulk", ports={103: "Baltimore", 826: "Norfolk", 818: "Newport News"}),
    "INDIA_DRY_IMP": dict(label="Indian coal ports", field="import_dry_bulk",
                          ports={777: "Mundra", 599: "Krishnapatnam", 883: "Paradip", 1367: "Visakhapatnam", 540: "Kandla", 290: "Dhamra", 534: "Kamarajar"}),
    "ARA_DRY_IMP": dict(label="Rotterdam and Amsterdam", field="import_dry_bulk", ports={1114: "Rotterdam", 45: "Amsterdam"}),
    "COKING_QLD": dict(label="Queensland coal ports", field="export_dry_bulk", ports={458: "Hay Point", 398: "Gladstone", 0: "Abbot Point"}),
    "ORE_PILBARA": dict(label="Pilbara ore ports", field="export_dry_bulk", ports={955: "Port Hedland", 276: "Dampier", 981: "Port Walcott"}),
    "ORE_BRAZIL": dict(label="Brazilian ore ports", field="export_dry_bulk", ports={506: "Itaqui", 1328: "Tubarao", 2045: "Itaguai", 422: "Guaiba Island", 166: "Acu"}),
    "ORE_CHINA_IMP": dict(label="Northern Chinese ore ports", field="import_dry_bulk",
                          ports={1195: "Shougang Jingtang", 1266: "Tangshan Jingtang", 1105: "Rizhao", 632: "Lanqiao", 1069: "Qingdao", 644: "Lianyungang"}),
}


# ---- the service

def read(layer, where, fields, session, size=2000):
    """Every row of a query. The service answers "Too many requests" in the body of a normal reply, so the body is checked."""
    rows, offset = [], 0
    while True:
        params = dict(where=where, outFields=",".join(fields), orderByFields="date", returnGeometry="false", resultOffset=offset, resultRecordCount=size, f="json")
        for attempt in range(len(PAUSES) + 1):
            try:
                r = session.get(LAYERS.format(layer), params=params, timeout=30)
                r.raise_for_status()
                payload = r.json()
                if "error" in payload:
                    raise ValueError(payload["error"].get("message", "PortWatch error"))
                break
            except (requests.RequestException, ValueError):
                if attempt == len(PAUSES):
                    raise
                time.sleep(PAUSES[attempt])
        batch = [f["attributes"] for f in payload.get("features", [])]
        rows += batch
        if not payload.get("exceededTransferLimit") or not batch:
            return rows
        offset += len(batch)


def day_of(value):
    """PortWatch dates come as text or as milliseconds, depending on the layer."""
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value / 1000, tz=timezone.utc).date().isoformat()
    return str(value)[:10]


def weekly(rows, fields):
    """Daily rows summed into weeks that end on Sunday. A week that is not complete is left out."""
    weeks = {}
    for row in rows:
        if not row.get("date"):
            continue
        d = date.fromisoformat(day_of(row["date"]))
        w = weeks.setdefault((d + timedelta(days=6 - d.weekday())).isoformat(), dict(days=0, **{f: 0 for f in fields}))
        w["days"] += 1
        for f in fields:
            w[f] += row.get(f) or 0
    return {end: w for end, w in sorted(weeks.items()) if w["days"] == 7}


def load(path):
    path = Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def _keep(path, data):
    Path(path).write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    return data


def _session(session):
    if session is None:
        session = requests.Session()
        session.headers["User-Agent"] = "Mozilla/5.0"
    return session


# ---- straits and canals

def update_straits(path, today, session=None):
    """Refresh data/chokepoints.json. The last file is kept when the read fails."""
    try:
        like = " OR ".join(f"portname LIKE '%{p}%'" for _, p in STRAITS.values())
        rows = read("Daily_Chokepoints_Data", f"date >= DATE '{today - timedelta(days=WINDOW_DAYS):%Y-%m-%d}' AND ({like})", ["date", "portname"] + SHIPS, _session(session))
        weeks = {}
        for name, pattern in STRAITS.values():
            w = weekly([r for r in rows if pattern.lower() in (r.get("portname") or "").lower()], SHIPS)
            if w:
                weeks[name] = [dict(week=end, **v) for end, v in w.items()]
        if not weeks:
            raise ValueError("no complete week")
        return _keep(path, dict(source="IMF PortWatch", fetched=today.isoformat(), weeks=weeks))
    except (requests.RequestException, ValueError, KeyError) as exc:
        log.warning("PortWatch straits failed, the last file is kept: %s", exc)
        return load(path)


def straits(data):
    """Ships a day in the last full week, against the same week a year earlier, and the line of the year."""
    out = []
    for key, (name, _) in STRAITS.items():
        weeks = ((data or {}).get("weeks") or {}).get(name)
        if not weeks:
            continue
        last = weeks[-1]
        ago = next((w for w in weeks if w["week"] == (date.fromisoformat(last["week"]) - timedelta(weeks=52)).isoformat()), None)

        def pair(field):
            now, then = last[field] / 7, ago[field] / 7 if ago else None
            return round(now, 1), None if not then else round((now / then - 1) * 100)

        now, chg = pair("n_total")
        tankers, tankers_chg = pair("n_tanker")
        bulk, bulk_chg = pair("n_dry_bulk")
        out.append(dict(k=key, n=name, week=last["week"], now=now, chg=chg, tankers=tankers, tankers_chg=tankers_chg, bulk=bulk, bulk_chg=bulk_chg,
                        line=[round(w["n_total"] / 7, 1) for w in weeks[-53:]]))
    return out


# ---- ports by trade

def build(by_port, groups=GROUPS):
    """Each group over the weeks that every port has, and each port's last four weeks against a year ago.

    Tonnes are kept in thousands a week and calls as counts.
    """
    seen = [w for w in by_port.values() if w]
    if not seen:
        return None
    d, last, weeks = date.fromisoformat(max(min(w) for w in seen)), date.fromisoformat(min(max(w) for w in seen)), []
    while d <= last:
        weeks.append(d.isoformat())
        d += timedelta(days=7)
    if len(weeks) < AVERAGE_WEEKS:
        return None
    recent = weeks[-AVERAGE_WEEKS:]
    earlier = [(date.fromisoformat(w) - timedelta(weeks=52)).isoformat() for w in recent]
    series, detail = {}, {}
    for key, g in groups.items():
        scale = 1 if g["field"] == CALLS else 1000
        value = lambda port, week: by_port.get(port, {}).get(week, {}).get(g["field"], 0) / scale
        mean = lambda port, some: round(sum(value(port, w) for w in some) / AVERAGE_WEEKS, 1)
        series[key] = [round(sum(value(p, w) for p in g["ports"]), 1) for w in weeks]
        detail[key] = [dict(name=name, now=mean(p, recent), year_ago=mean(p, earlier) if earlier[0] in weeks else None) for p, name in g["ports"].items()]
    return dict(weeks=weeks, groups=series, ports=detail)


def update_flows(path, today, session=None, groups=GROUPS):
    """Refresh data/port_flows.json. The last file is kept when the read fails."""
    session = _session(session)
    fields = sorted({g["field"] for g in groups.values()})
    try:
        by_port, started = {}, time.monotonic()
        for port in sorted({p for g in groups.values() for p in g["ports"]}):
            if time.monotonic() - started > BUDGET:
                raise ValueError("PortWatch is too slow today")
            by_port[port] = weekly(read("Daily_Ports_Data", f"portid='port{port}' AND date >= DATE '{today - timedelta(days=WINDOW_DAYS):%Y-%m-%d}'", ["date"] + fields, session, 1000), fields)
        built = build(by_port, groups)
        if not built:
            raise ValueError("no complete week")
        return _keep(path, dict(source="IMF PortWatch", fetched=today.isoformat(), **built))
    except (requests.RequestException, ValueError, KeyError) as exc:
        log.warning("PortWatch ports failed, the last file is kept: %s", exc)
        return load(path)


def flows(data, groups=GROUPS):
    """{group: last four weeks, against the same weeks a year earlier}."""
    weeks = (data or {}).get("weeks") or []
    out = {}
    for key, g in groups.items():
        values = ((data or {}).get("groups") or {}).get(key)
        if not values or len(values) != len(weeks):
            continue
        calls = g["field"] == CALLS
        scale = 1 if calls else 1000
        now = sum(values[-AVERAGE_WEEKS:]) / AVERAGE_WEEKS
        then = sum(values[-52 - AVERAGE_WEEKS:-52]) / AVERAGE_WEEKS if len(values) >= 52 + AVERAGE_WEEKS else None
        out[key] = dict(n=g["label"], what=MEASURES[g["field"]], u="calls a week" if calls else "Mt a week", week=weeks[-1], dark=bool(g.get("dark")),
                        now=round(now / scale, 2), chg=None if not then else round((now / then - 1) * 100),
                        line=[round(v / scale, 3) for v in values[-56:]],
                        ports=[dict(n=p["name"], now=round(p["now"] / scale, 2), ago=None if p["year_ago"] is None else round(p["year_ago"] / scale, 2)) for p in data.get("ports", {}).get(key, [])])
    return out
