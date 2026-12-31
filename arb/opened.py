"""The box at the top of the overview. What is open this morning, how much room it has and what could open next."""

NEAR = 0.30        # a shut arb is close when freight has to fall by less than this share to open it


def lot(row):
    """Size of the cargo behind the P&L, '37 kt' or '0.53 Mbbl'."""
    margin, pnl = row.get("margin"), row.get("pnl_musd")
    if not margin or pnl is None:
        return ""
    units, unit = pnl * 1e6 / margin, row["unit"].split("/")[-1]
    if unit == "bbl":
        return f"{units / 1e6:.2f} Mbbl"
    if unit == "MMBtu":
        return f"{units / 1e6:.1f} TBtu"
    return f"{units / 1000:,.0f} kt"


def streak(history, route_id, today):
    """(first day of the run of Open that leads to today, True when the arb was never anything else)."""
    days = sorted((r for r in history if r["route_id"] == route_id and r["date"] < today), key=lambda r: r["date"])
    first = None
    for r in reversed(days):
        if r["status"] != "Open":
            break
        first = r["date"]
    return first, bool(days) and first == days[0]["date"]


def room(row):
    """How far freight can rise before the arb shuts, as a share of today's freight. Negative when it is shut."""
    freight, limit = row.get("freight"), row.get("breakeven_freight")
    if not freight or freight <= 0 or limit is None:
        return None
    return (limit - row.get("threshold", 0.0)) / freight - 1


def box(trades, history, today, markets=()):
    """`trades` are the arbs a trader can put on. `markets` come from news.assemble and give the news of each arb."""
    news = {r["route_id"]: m for m in markets for r in m["routes"]}
    rows, near = [], []
    for r in trades:
        left = room(r)
        row = dict(route=r["route"], route_id=r["route_id"], page=r["page"], margin=r["margin"], unit=r["unit"], vessel=r.get("vessel"),
                   pnl=r.get("pnl_musd"), lot=lot(r), room=left, status=r["status"], news=news.get(r["route_id"]))
        if r["status"] == "Open":
            row["since"], row["always"] = streak(history, r["route_id"], today)
            rows.append(row)
        elif left is not None and -NEAR <= left <= 0:
            near.append(row)
    rows.sort(key=lambda r: r["pnl"] or 0, reverse=True)
    near.sort(key=lambda r: r["room"], reverse=True)
    return dict(rows=rows, near=near[:3], total=len(trades), always=[r for r in rows if r["always"]],
                first=min((h["date"] for h in history), default=None))
