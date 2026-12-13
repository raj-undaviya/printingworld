"""Read adapters. Sales are flows, balances use the cutoff, plant stock is current."""

from calendar import monthrange
from collections import Counter
from datetime import timedelta
from decimal import Decimal
from typing import Literal, TypedDict

from .scenario import CHANNELS, DAY, GOAL, KINDS, STAGES, TARGET_END, TARGET_START


class Metric(TypedDict):
    value: int | float | None
    comparison: int | float | None
    unit: str
    scope: str
    period: list[str]
    availability: Literal["available", "unavailable"]
    source: str
    updated: str | None


UNITS = {
    "revenue": "INR",
    "expenses": "INR",
    "gross": "INR",
    "net": "INR",
    "orders": "orders",
    "ar": "INR",
    "active": "jobs",
    "utilization": "%",
    "ap": "INR",
    "opex": "INR",
    "cash": "INR",
    "completed": "jobs",
    "failed": "runs",
    "consumed": "kg",
}


def target(asof, recognized):
    left = max(0, (TARGET_END - max(asof, TARGET_START)).days + 1)
    months = Decimal(0)
    cursor = max(TARGET_START, asof)
    while cursor <= TARGET_END:
        n = monthrange(cursor.year, cursor.month)[1]
        months += Decimal(n - cursor.day + 1) / n
        cursor += timedelta(days=n - cursor.day + 1)
    gap = max(0, GOAL - recognized) if recognized is not None else None
    return {
        "goal": GOAL,
        "start": str(TARGET_START),
        "end": str(TARGET_END),
        "days": left,
        "actual": recognized,
        "remaining": gap,
        "achievement": float(Decimal(recognized) * 100 / GOAL)
        if recognized is not None
        else None,
        "pace": float(round(Decimal(gap) / months, 2))
        if gap is not None and months
        else None,
    }


def period_values(r, start, end, vertical, channel):
    def inside(item):
        return str(start) <= item["day"] <= str(end)

    def allowed(o):
        return (channel == "All" or channel == o["channel"]) and (
            vertical == "All" or (vertical == "Filament") == (o["kind"] == "Filament")
        )

    sales = {o["id"]: o for o in r["orders"] if allowed(o)}
    orders = [o for o in sales.values() if inside(o)]
    inv = {
        i["id"]: i
        for i in r["invoices"]
        if i["order"] in sales and i["day"] <= str(end)
    }
    posted = [i for i in inv.values() if inside(i)]
    rev = sum(i["amount"] for i in posted)
    cost = sum(i["cost"] for i in posted)
    ar = sum(i["amount"] for i in inv.values()) - sum(
        p["amount"]
        for p in r["payments"]
        if p["invoice"] in inv and p["day"] <= str(end)
    )
    scoped = vertical != "All" or channel != "All"
    op = sum(e["amount"] for e in r["expenses"] if inside(e))

    def total(key):
        return sum(p["amount"] for p in r[key] if inside(p))

    def balance(key):
        return sum(p["amount"] for p in r[key] if p["day"] <= str(end))

    cap = [a for a in r["capacity"] if inside(a)]
    scheduled = sum(a["scheduled"] for a in cap)
    util = (
        round(sum(a["running"] for a in cap) * 100 / scheduled, 1)
        if scheduled and start >= DAY - timedelta(days=13) and end <= DAY
        else None
    )
    values = {
        "revenue": rev,
        "gross": rev - cost,
        "expenses": None if scoped else cost + op,
        "net": None if scoped else rev - cost - op,
        "orders": len(orders),
        "ar": ar,
        "active": sum(j["state"] == "Printing" for j in r["jobs"]),
        "utilization": util,
        "ap": balance("bills") - balance("settlements"),
        "opex": op,
        "cash": total("payments") - total("settlements") - op,
        "completed": sum(j["state"] == "Completed" and inside(j) for j in r["jobs"]),
        "failed": sum(j["state"] == "Failed" and inside(j) for j in r["runs"]),
        "consumed": -sum(
            m["grams"]
            for m in r["movements"]
            if inside(m) and m["reason"] == "production"
        )
        / 1000,
    }
    daily = Counter()
    kinds = dict.fromkeys(KINDS, 0)
    channels = dict.fromkeys(CHANNELS, 0)
    for i in posted:
        daily[i["day"]] += i["amount"]
        o = sales[i["order"]]
        kinds[o["kind"]] += i["amount"]
        channels[o["channel"]] += i["amount"]
    stages = Counter(o["status"] for o in orders)
    return values, {
        "series": [
            daily[str(start + timedelta(days=i))] for i in range((end - start).days + 1)
        ],
        "verticals": kinds,
        "channels": channels,
        "stages": {k: stages[k] for k in STAGES},
        "recent": sorted(orders, key=lambda o: o["day"], reverse=True)[:10],
    }


def operations(r):
    machines = {p["id"]: p["model"] for p in r["printers"]}
    fleet = Counter(p["state"] for p in r["printers"] if p["state"] != "Uncommissioned")
    queue = [
        {
            "id": j["id"],
            "state": j["state"],
            "printer": machines.get(j["printer"]),
            "eta": j["eta"],
        }
        for j in r["jobs"]
        if j["state"] in ["Queued", "Printing"]
    ]
    received = {g["purchase"] for g in r["receipts"]}
    pending = [p for p in r["purchases"] if p["id"] not in received]
    paid = Counter()
    for t in r["settlements"]:
        paid[t["bill"]] += t["amount"]
    catalog = {v["id"]: v for v in r["filaments"]}
    stock = []
    for lot in r["lots"]:
        if not lot["active"]:
            continue
        g = sum(m["grams"] for m in r["movements"] if m["lot"] == lot["id"])
        free = g - lot["reserved"]
        product = catalog[lot["product"]]
        stock.append(
            {
                "lot": lot["id"],
                "material": product["material"],
                "colour": product["colour"],
                "kg": g / 1000,
                "spools": free // 1000,
                "reserved": lot["reserved"] / 1000,
                "internal": lot["internal"] / 1000,
                "sellable": (free - lot["internal"]) / 1000,
                "incoming": sum(
                    p["grams"] for p in pending if p["product"] == lot["product"]
                )
                / 1000,
                "status": "Out of stock"
                if not free
                else "Low"
                if free <= 2000
                else "OK",
            }
        )
    return {
        "stock": stock,
        "queue": sorted(queue, key=lambda j: j["id"]),
        "fleet": {k: fleet[k] for k in ["Printing", "Idle", "Maintenance", "Offline"]},
        "purchases": pending,
        "bills": sum(paid[b["id"]] < b["amount"] for b in r["bills"]),
        "alerts": [a["subject"] for a in r["alerts"] if a["open"]],
        "activity": [
            o["id"] + " · " + o["status"]
            for o in sorted(
                r["orders"],
                key=lambda x: (x["day"], x["status"] == "Confirmed"),
                reverse=True,
            )[:2]
        ]
        + [j["id"] + " · " + j["state"] for j in queue[:2]],
    }


def dashboard(
    rows,
    start,
    end,
    vertical="All",
    channel="All",
    compare=True,
    *,
    today,
    show_goal=True,
):
    source = "demo" if rows is not None else "live"
    asof = DAY if rows is not None else today
    delta = end - start + timedelta(days=1)
    prior = start - delta
    now = {}
    old = {}
    sales = None
    plant = None
    actual = None
    if rows is not None:
        now, sales = period_values(rows, start, end, vertical, channel)
        if compare:
            old, previous = period_values(
                rows, prior, start - timedelta(days=1), vertical, channel
            )
            sales["previous"] = previous["series"]
        plant = operations(rows)
        actual = sum(
            i["amount"]
            for i in rows["invoices"]
            if str(TARGET_START) <= i["day"] <= str(min(TARGET_END, asof))
        )
    metrics: dict[str, Metric] = {}
    for k, unit in UNITS.items():
        value = now.get(k)
        scope = (
            "Current fleet"
            if k == "active"
            else "Branch"
            if k
            in ["utilization", "ap", "opex", "cash", "completed", "failed", "consumed"]
            else "Selection"
        )
        metrics[k] = {
            "value": value,
            "comparison": old.get(k) if k != "active" and value is not None else None,
            "unit": unit,
            "scope": scope,
            "period": [str(asof)] if k == "active" else [str(start), str(end)],
            "availability": "available" if value is not None else "unavailable",
            "source": source,
            "updated": str(asof) if rows else None,
        }
    return {
        "mode": source,
        "asOf": str(asof),
        "prior": [str(prior), str(start - timedelta(days=1))] if compare else None,
        "metrics": metrics,
        "sales": sales,
        "operations": plant,
        "target": target(asof, actual) if show_goal else None,
    }
