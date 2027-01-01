"""What American importers paid to bring copper and steel coil from Europe.

US customs write down the value of a cargo before and after its trip. The difference is what the trip cost, freight,
insurance and handling together. UN Comtrade publishes these figures every month, free and without a key, about two
months late. No exchange and no free page gives a rate for these cargoes, so this is the nearest thing to a real price.
"""

import json
import logging
import time
from pathlib import Path

import requests

log = logging.getLogger(__name__)

URL = "https://comtradeapi.un.org/public/v1/preview/C/M/HS"
US = 842
EUROPE = {"40": "AT", "56": "BE", "100": "BG", "191": "HR", "203": "CZ", "208": "DK", "233": "EE", "246": "FI", "251": "FR", "276": "DE", "300": "GR", "348": "HU", "372": "IE", "380": "IT",
          "428": "LV", "440": "LT", "442": "LU", "528": "NL", "579": "NO", "616": "PL", "620": "PT", "642": "RO", "688": "RS", "703": "SK", "705": "SI", "724": "ES", "752": "SE", "757": "CH", "826": "GB"}
COIL = ["720825", "720826", "720827", "720836", "720837", "720838", "720839"]
GOODS = {"copper": (["740311"], set(EUROPE.values())),         # cathodes, from anywhere in Europe
         "coil": (COIL, {"BE", "DE"})}                         # hot rolled coil that sails from Antwerp. Dutch coil leaves from the quay of its mill and costs less
MONTHS = range(3, 7)       # a month holds few cargoes, so the last three are read together, and up to six when there is too little
LEAST = 100                # tonnes under which a country does not count
ENOUGH = 1000              # tonnes under which there is no figure at all
STALE = 8                  # months after which a figure says nothing of today
KEEP = 15                  # months kept in the file


def read(month, get=requests.get):
    """{goods: {country: [dollars paid for the trip, tonnes]}} of one month, empty when it is not published yet."""
    r = get(URL, params=dict(period=month.replace("-", ""), reporterCode=US, flowCode="M", cmdCode=",".join(c for codes, _ in GOODS.values() for c in codes)), timeout=30)
    r.raise_for_status()
    out = {}
    for x in r.json().get("data") or []:
        place = EUROPE.get(str(x["partnerCode"]))
        whole = not x["partner2Code"] and not x["motCode"] and x["customsCode"] == "C00"         # the other lines are parts of this one
        if not (place and whole and x["netWgt"] and x["cifvalue"] and x["fobvalue"]):
            continue
        for goods, (codes, places) in GOODS.items():
            if x["cmdCode"] in codes and place in places:
                row = out.setdefault(goods, {}).setdefault(place, [0, 0])
                row[0] += x["cifvalue"] - x["fobvalue"]
                row[1] += x["netWgt"] / 1000
    return {g: {p: [round(a), round(t, 1)] for p, (a, t) in sorted(rows.items())} for g, rows in out.items()}


def load(path):
    path = Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def update(path, today, get=requests.get, pause=time.sleep):
    """Asks for the months that may have come out since the last one kept. A refusal leaves the file as it is."""
    kept = load(path)
    newest, n = max(kept, default=""), today.year * 12 + today.month - 1
    for back in range(1, 7):
        month = "%d-%02d" % ((n - back) // 12, (n - back) % 12 + 1)
        if month <= newest:
            break
        try:
            found = read(month, get)
        except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
            log.warning("customs of %s failed: %s", month, exc)
            break
        if found:
            kept[month] = found
        pause(3)                                           # the site refuses calls that follow each other too fast
    kept = dict(sorted(kept.items())[-KEEP:])
    Path(path).write_text("{\n" + ",\n".join(f' "{m}": {json.dumps(v)}' for m, v in kept.items()) + "\n}\n", encoding="utf-8")
    return kept


def paid(kept, goods, today):
    """{v: dollars a tonne, m: the months read, t: tonnes}, or None.

    The countries are put in order of what they paid, and the figure is that of the country in the middle of the tonnes.
    A few dear cargoes, sold delivered to the door, would pull an average far from what most importers pay.
    """
    months = sorted(m for m in kept if kept[m].get(goods))
    if not months or today.year * 12 + today.month - int(months[-1][:4]) * 12 - int(months[-1][5:]) > STALE:
        return None
    for n in MONTHS:
        total = {}
        for m in months[-n:]:
            for place, (dollars, tonnes) in kept[m][goods].items():
                row = total.setdefault(place, [0, 0])
                row[0] += dollars
                row[1] += tonnes
        rows = sorted((d / t, t) for d, t in total.values() if t >= LEAST)
        tonnes, seen = sum(t for _, t in rows), 0
        if tonnes < ENOUGH:
            continue
        for v, t in rows:
            seen += t
            if seen >= tonnes / 2:
                return dict(v=round(v, 1), m=months[-n:], t=round(tonnes))
    return None
