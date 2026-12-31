"""The feeds of 31 December 2026, kept as files so that the tests and a local build need no network."""
import json
from pathlib import Path

from arb import prices

HERE = Path(__file__).parent / "fixtures"
MARKET = json.loads((HERE / "market.json").read_text(encoding="utf-8"))
FUNDS = json.loads((HERE / "funds.json").read_text(encoding="utf-8"))


class Reply:
    def __init__(self, data, status=200, content=b""):
        self.data, self.status_code, self.content = data, status, content

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests
            raise requests.HTTPError(str(self.status_code))

    def json(self):
        return self.data


def scanner(url, json=None, **_):
    """TradingView's scanner."""
    if "symbols" in json:
        rows = [{"s": "FX:EURUSD", "d": [MARKET["euro"]]}] if "forex" in url else MARKET["board"]
        return Reply({"data": rows})
    root, exchange = json["filter"][1]["right"][1:].split("[")[0], json["filter"][0]["right"]
    key = next(k for k, c in prices.CURVES.items() if (c["root"], c["exchange"]) == (root, exchange))
    return Reply({"data": MARKET["curves"].get(key, [])})


def funds(url, params=None, **_):
    """The daily holdings of BDRY and BWET."""
    fund = url.split("/funds/")[1].split("/")[0]
    day = url.split("/holdings")[1].strip("/")
    if day:
        doc = FUNDS.get(f"{fund} {day}")
        return Reply(doc, 200 if doc else 404)
    return Reply({"documents": [FUNDS[max(k for k in FUNDS if k.startswith(fund))]]})


def history(fund):
    """A year of closes of one of the two funds, every fifth day."""
    return json.loads((HERE / "funds_year.json").read_text(encoding="utf-8"))[fund]
