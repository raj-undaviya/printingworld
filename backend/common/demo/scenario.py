"""Fictional PW scenario. Adapter inputs in whole INR and grams, no ORM models."""

from datetime import date, timedelta
from random import Random

VERSION = "pw-2026.12-v1"
DAY = date(2026, 12, 13)
START = DAY - timedelta(days=6)
TARGET_START = date(2026, 12, 1)
TARGET_END = date(2027, 11, 30)
GOAL = 10_000_000
CHANNELS = ("Ecommerce", "Retail", "Wholesale & B2B", "Custom orders")
KINDS = ("Printed products", "Custom manufacturing", "Filament")
STAGES = (
    "New",
    "Confirmed",
    "In production",
    "Ready for dispatch",
    "Shipped",
    "Delivered",
    "Cancelled",
)


def directory(r, rng, n):
    r["organizations"] = [
        {
            "id": "PW",
            "name": "PrintingWorld",
            "currency": "INR",
            "timezone": "Asia/Kolkata",
            "fy_start": "04-01",
            "gst": "Planned",
            "goal": GOAL,
            "start": str(TARGET_START),
            "end": str(TARGET_END),
        }
    ]
    r["branches"] = [
        {
            "id": "PW-HQ",
            "organization": "PW",
            "name": "PrintingWorld HQ",
            "location": "Surat, Gujarat, India",
        }
    ]
    for kind, count in [("customers", n), ("suppliers", 12), ("employees", 15)]:
        r[kind] = [
            {
                "id": f"{kind}-{i}",
                "name": f"{rng.choice(['Amber', 'Cobalt', 'Orchid', 'Saffron', 'Pearl'])} {kind[:-1].title()} {i:03}",
                "email": f"{kind}{i}@example.invalid",
                "address": f"Demo Lane {i}, Model City",
            }
            for i in range(1, count + 1)
        ]
    r["products"] = [
        {
            "id": f"P{i}",
            "name": f"{['Lamp', 'Bracket', 'Planter', 'Enclosure'][i % 4]} {i + 1}",
            "kind": "printed",
        }
        for i in range(60)
    ]
    r["filaments"] = [
        {
            "id": f"F{i}",
            "material": ["PLA", "PETG", "ABS", "ASA", "TPU"][i % 5],
            "colour": [
                "Black",
                "Blue",
                "White",
                "Mint",
                "Coral",
                "Sand",
                "Gold",
                "Grey",
            ][i % 8],
        }
        for i in range(40)
    ]


def sales(r, rng):
    orders = []
    invoices = []
    payments = []
    quotes = []

    def sell(
        day, value, segment, channel, status="Delivered", cost=None, credit=0, grams=0
    ):
        i = len(orders)
        customer = rng.choice(r["customers"])["id"]
        product = "F0" if segment == 2 else f"P{i % 60}"
        oid = (
            f"S{i + 2:03}"
            if not (
                day == DAY
                and status == "Confirmed"
                and not any(x["id"] == "S01" for x in orders)
            )
            else "S01"
        )
        order = {
            "id": oid,
            "day": str(day),
            "customer": customer,
            "product": product,
            "amount": value,
            "kind": KINDS[segment],
            "channel": CHANNELS[channel],
            "status": status,
            "grams": grams,
        }
        if i < 100:
            quotes.append(
                {
                    "id": f"Q{i}",
                    "customer": customer,
                    "product": product,
                    "amount": value,
                    "day": str(day - timedelta(days=2)),
                }
            )
            order["quote"] = quotes[-1]["id"]
        orders.append(order)
        if status == "Delivered":
            inv = {
                "id": f"I{i}",
                "order": oid,
                "day": str(day),
                "amount": value,
                "cost": value * 3 // 5 if cost is None else cost,
            }
            invoices.append(inv)
            if value > credit:
                payments.append(
                    {
                        "id": f"R{i}",
                        "invoice": inv["id"],
                        "amount": value - credit,
                        "day": str(day),
                    }
                )

    for i in range(368):
        sell(
            date(2026, 6, 1) + timedelta(days=i * 180 // 368),
            1000 if i >= 318 else rng.randrange(12, 90) * 100,
            0,
            i % 3,
            credit=1000 if i >= 318 else 0,
        )
    for offset, total in enumerate([30, 40, 50, 40, 60, 60, 70]):
        for share in [400, 600]:
            sell(START - timedelta(days=7 - offset), total * share, 0, offset % 3)
    for i in range(20):
        sell(
            date(2026, 11, 15) + timedelta(days=i // 2),
            2000,
            0,
            i % 3,
            "Cancelled" if i % 2 else "Shipped",
        )
    # Individual sales grouped by day and product/channel classification, in thousands.
    classes = [(0, 0), (0, 1), (0, 2), (1, 2), (1, 3), (2, 0), (2, 1), (2, 2)]
    week = [
        [(0, 18), (0, 22)],
        [(0, 25), (0, 25)],
        [(0, 10), (1, 38), (2, 12)],
        [(2, 18), (3, 32)],
        [(3, 10), (4, 42), (5, 18)],
        [(5, 20), (5, 30), (6, 20)],
        [(6, 26), (7, 24), (7, 30)],
    ]
    for offset, lines in enumerate(week):
        for code, k in lines:
            segment, channel = classes[code]
            sell(
                START + timedelta(days=offset),
                k * 1000,
                segment,
                channel,
                cost=k * 600 + (8000 if code == 4 else 0),
                credit=12000 if code == 4 else 0,
                grams=(k * 1000 // 1500) * 1000 if segment == 2 else 0,
            )
    # Assign remaining full spools to the largest shipment.
    shipped = [o for o in orders if o["grams"]]
    max(shipped, key=lambda o: o["amount"])["grams"] += 112000 - sum(
        o["grams"] for o in shipped
    )
    for stage, count in zip(STAGES, [4, 6, 6, 4, 8, 0, 2]):
        for i in range(count):
            sell(
                DAY if stage in ("Confirmed", "New") else START + timedelta(days=i % 5),
                rng.randrange(8, 42) * 500,
                1,
                3,
                stage,
            )
    r.update(orders=orders, invoices=invoices, payments=payments, quotes=quotes)
    r["expenses"] = [
        {
            "id": f"E{i}",
            "day": str(
                date(2026, 6, 1) + timedelta(days=i)
                if i < 112
                else START + timedelta(days=(i - 112) % 7)
            ),
            "amount": rng.randrange(5, 80) * 100 if i < 112 else 10000,
            "category": ["Power", "Labour", "Rent", "Freight"][i % 4],
        }
        for i in range(120)
    ]


def factory(r):
    models = ["Prusa MK4", "Bambu P1S", "Creality K1", "Voron 2.4", "Prusa XL"]
    r["printers"] = [
        {
            "id": f"M{i}",
            "model": models[i % 5],
            "state": "Printing"
            if i < 6
            else "Idle"
            if i == 6
            else "Maintenance"
            if i == 7
            else "Uncommissioned",
        }
        for i in range(10)
    ]
    r["capacity"] = [
        {
            "id": f"H{i}-{day}",
            "printer": f"M{i}",
            "day": str(START + timedelta(days=day)),
            "scheduled": 600 if day == 6 else 700,
            "running": (450 if day == 6 else 525) if day >= 0 else 420,
        }
        for i in range(8)
        for day in range(-7, 7)
    ]
    queue = [o for o in r["orders"] if o["status"] == "In production"] + [
        o for o in r["orders"] if o["status"] == "Confirmed"
    ][:2]
    completed = [
        o for o in r["orders"] if o["day"] < str(START) and o["status"] == "Delivered"
    ][:160] + [
        o
        for o in r["orders"]
        if o["day"] >= str(START)
        and o["status"] == "Delivered"
        and o["kind"] != "Filament"
    ]
    completed.append(
        next(o for o in r["orders"] if o["status"] == "Ready for dispatch")
    )
    jobs = []
    for i, o in enumerate(queue + completed):
        state = "Printing" if i < 6 else "Queued" if i < 8 else "Completed"
        jobs.append(
            {
                "id": f"J{i + 1:02}",
                "order": o["id"],
                "printer": None if state == "Queued" else f"M{i % 8}",
                "operator": f"employees-{1 + i % 15}",
                "day": str(DAY) if i < 8 else o["day"],
                "state": state,
                "eta": ["16:30", "17:15", "17:40", "18:00", "18:45", "19:20"][i]
                if i < 6
                else None,
            }
        )
    r["jobs"] = jobs
    r["runs"] = [
        {"id": "run-" + j["id"], "job": j["id"], "day": j["day"], "state": j["state"]}
        for j in jobs
        if j["state"] != "Queued"
    ]
    r["runs"].append(
        {
            "id": "retry-original",
            "job": jobs[-1]["id"],
            "day": str(DAY),
            "state": "Failed",
        }
    )
    r["alerts"] = [
        {
            "id": f"A{i}",
            "subject": "Maintenance · M7"
            if i == 0
            else "Low stock · PETG Blue"
            if i == 1
            else f"Service completed · M{i % 8}",
            "open": i < 2,
            "day": str(DAY - timedelta(days=max(0, i - 1))),
        }
        for i in range(15)
    ]


def supply(r):
    purchases = []
    receipts = []
    lots = []
    moves = []
    for i in range(35):
        day = (
            date(2026, 5, 1) + timedelta(days=i * 5)
            if i < 32
            else [date(2026, 12, 4), START, DAY][i - 32]
        )
        amount = 10000 if i < 32 else [78000, 260000, 18000][i - 32]
        po = {
            "id": f"PO{i}",
            "supplier": f"suppliers-{1 + i % 12}",
            "day": str(day),
            "amount": amount,
            "product": "F1"
            if i == 34
            else f"F{i + 2}"
            if i < 28
            else "F0"
            if i in [32, 33]
            else "components",
            "grams": 12000
            if i == 34
            else 5000
            if i < 28
            else 125000
            if i == 32
            else 40000
            if i == 33
            else 0,
        }
        purchases.append(po)
        if i == 34:
            po["due"] = str(DAY + timedelta(days=3))
            continue
        receipt = {"id": f"GR{i}", "purchase": po["id"], "day": str(day)}
        receipts.append(receipt)
        if i < 28:
            key = f"L{i + 3:02}"
            lots.append(
                {
                    "id": key,
                    "product": po["product"],
                    "receipt": receipt["id"],
                    "reserved": 0,
                    "internal": 0,
                    "active": False,
                }
            )
            moves.extend(
                [
                    {"lot": key, "day": str(day), "grams": 5000, "reason": "receipt"},
                    {
                        "lot": key,
                        "day": str(day + timedelta(days=1)),
                        "grams": -5000,
                        "reason": "transfer out",
                    },
                ]
            )
    # Multi-line receipt: PLA and PETG. Other supplier costs include components.
    purchases[32]["lines"] = {"F0": 121000, "F1": 4000}
    purchases[32]["product"] = "mixed"
    lots.extend(
        [
            {
                "id": "L01",
                "product": "F0",
                "receipt": "GR32",
                "reserved": 8000,
                "internal": 6000,
                "active": True,
            },
            {
                "id": "L02",
                "product": "F1",
                "receipt": "GR32",
                "reserved": 2000,
                "internal": 2000,
                "active": True,
            },
        ]
    )
    for lot, g, idx in [("L01", 121000, 32), ("L02", 4000, 32), ("L01", 40000, 33)]:
        moves.append(
            {
                "lot": lot,
                "day": receipts[idx]["day"],
                "grams": g,
                "reason": "receipt",
                "receipt": f"GR{idx}",
            }
        )
    for order in r["orders"]:
        if order["grams"]:
            moves.append(
                {
                    "lot": "L01",
                    "day": order["day"],
                    "grams": -order["grams"],
                    "reason": "sale",
                    "order": order["id"],
                }
            )
    for j in r["jobs"]:
        if j["state"] == "Completed" and j["day"] >= str(START):
            moves.append(
                {
                    "lot": "L01",
                    "day": j["day"],
                    "grams": -1000,
                    "reason": "production",
                    "job": j["id"],
                }
            )
    moves.append(
        {
            "lot": "L01",
            "day": str(DAY),
            "grams": -1000,
            "reason": "production",
            "job": "J01",
        }
    )
    r.update(
        purchases=purchases,
        receipts=receipts,
        lots=lots,
        movements=[dict(id=f"V{i}", **m) for i, m in enumerate(moves)],
    )
    r["bills"] = [
        {"id": f"B{i}", "purchase": p["id"], "day": p["day"], "amount": p["amount"]}
        for i, p in enumerate(purchases[:-1])
    ]
    r["settlements"] = [
        {
            "id": f"T{i}",
            "bill": b["id"],
            "day": str(START) if i >= 32 else b["day"],
            "amount": b["amount"] - (30000 if i == 33 else 0),
        }
        for i, b in enumerate(r["bills"])
    ]


def generate(seed=252, customers=250):
    if not 1 <= customers <= 1000:
        raise ValueError("Invalid size")
    rng = Random(seed)
    rows = {}
    directory(rows, rng, customers)
    sales(rows, rng)
    factory(rows)
    supply(rows)
    return rows
