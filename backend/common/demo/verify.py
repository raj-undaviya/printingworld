"""Cross-module validation before preview publication."""

from collections import Counter

from .scenario import DAY


def validate(rows):
    ids = {k: {d["id"] for d in group} for k, group in rows.items()}
    refs = {
        "customer": "customers",
        "supplier": "suppliers",
        "quote": "quotes",
        "printer": "printers",
        "order": "orders",
        "operator": "employees",
        "job": "jobs",
        "invoice": "invoices",
        "purchase": "purchases",
        "receipt": "receipts",
        "lot": "lots",
        "bill": "bills",
        "organization": "organizations",
    }
    for kind, group in rows.items():
        if len(ids[kind]) != len(group):
            raise ValueError("Duplicate scenario ID")
        for d in group:
            if d.get("day", "") > str(DAY):
                raise ValueError("Future event")
            for field, target in refs.items():
                if d.get(field) and d[field] not in ids[target]:
                    raise ValueError("Dangling demo relationship")
            if "product" in d and d["product"] not in ids["products"] | ids[
                "filaments"
            ] | {"mixed", "components"}:
                raise ValueError("Unknown product")
    orders = {d["id"]: d for d in rows["orders"]}
    if len({x["order"] for x in rows["invoices"]}) != len(rows["invoices"]) or any(
        orders[x["order"]]["amount"] != x["amount"]
        or orders[x["order"]]["status"] != "Delivered"
        for x in rows["invoices"]
    ):
        raise ValueError("Bad invoice")
    for ledger, movements, key in [
        ("invoices", "payments", "invoice"),
        ("bills", "settlements", "bill"),
    ]:
        paid = Counter()
        for p in rows[movements]:
            paid[p[key]] += p["amount"]
        if any(paid[x["id"]] > x["amount"] for x in rows[ledger]):
            raise ValueError("Overpayment")
    grams = Counter()
    for m in sorted(rows["movements"], key=lambda x: x["day"]):
        grams[m["lot"]] += m["grams"]
        if grams[m["lot"]] < 0:
            raise ValueError("Negative stock")
    for lot in rows["lots"]:
        if lot["internal"] + lot["reserved"] > grams[lot["id"]]:
            raise ValueError("Over-allocation")
    busy = [j["printer"] for j in rows["jobs"] if j["state"] == "Printing"]
    if sorted(busy) != sorted(
        p["id"] for p in rows["printers"] if p["state"] == "Printing"
    ):
        raise ValueError("Printer conflict")
