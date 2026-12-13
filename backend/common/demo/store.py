"""Only this module resolves the demo namespace. Never use a request-supplied target."""

import hashlib
import json
import os
from collections import Counter, defaultdict

from django.conf import settings
from django.db import connection
from django.utils import timezone
from pymongo.write_concern import WriteConcern

from config.security import check_roles

from .scenario import DAY, VERSION, generate
from .verify import validate

NAMESPACE = "printingworld.erp.demo"
MANIFEST = NAMESPACE + ":manifest"


def enabled():
    return (
        settings.DEBUG
        and settings.SETTINGS_MODULE
        == os.getenv("DJANGO_SETTINGS_MODULE")
        == "config.settings.dev"
        and settings.MONGODB_DATABASE
        == os.getenv("MONGODB_DATABASE")
        == "printingworld_dev"
        and settings.MONGODB_URI.startswith("mongodb+srv://")
        and settings.MONGODB_URI == os.getenv("MONGODB_URI")
    )


def collection():
    if not enabled():
        raise ValueError("Demo disabled")
    connection.ensure_connection()
    db = connection.database
    check_roles(db, allow_dev_atlas_grant=True)
    target = db.client["printingworld_demo"]
    target.list_collection_names(filter={"name": "erp_demo"})
    col = target["erp_demo"]
    guard(col)
    return col


def guard(col):
    if (
        not enabled()
        or col.full_name != "printingworld_demo.erp_demo"
        or col.database.client is not connection.database.client
    ):
        raise ValueError("Invalid demo target")


def digest(docs):
    return hashlib.sha256(
        json.dumps(
            sorted(docs, key=lambda d: d["_id"]), sort_keys=True, separators=(",", ":")
        ).encode()
    ).hexdigest()


def prepare(seed, customers):
    if timezone.localdate() < DAY:
        raise ValueError("Future dataset")
    rows = generate(seed, customers)
    validate(rows)
    docs = [
        {
            "_id": f"{NAMESPACE}:{kind}:{item['id']}",
            "namespace": NAMESPACE,
            "version": VERSION,
            "kind": kind,
            "data": item,
        }
        for kind, items in rows.items()
        for item in items
    ]
    manifest = {
        "_id": MANIFEST,
        "namespace": NAMESPACE,
        "version": VERSION,
        "seed": seed,
        "customers": customers,
        "counts": dict(Counter(x["kind"] for x in docs)),
        "digest": digest(docs),
    }
    return [manifest, *docs]


def verify(docs):
    manifest = next((d for d in docs if d["_id"] == MANIFEST), None)
    data = [d for d in docs if d["_id"] != MANIFEST]
    if (
        not manifest
        or manifest["version"] != VERSION
        or manifest["digest"] != digest(data)
        or manifest["counts"] != dict(Counter(x["kind"] for x in data))
    ):
        raise ValueError("Demo missing or inconsistent")
    return manifest


def load():
    docs = list(collection().find({"namespace": NAMESPACE}))
    verify(docs)
    rows = defaultdict(list)
    for d in docs:
        if d["_id"] != MANIFEST:
            rows[d["kind"]].append(d["data"])
    return dict(rows)


def manage(*, apply, reset, seed, customers):
    col = collection()
    expected = prepare(seed, customers)

    def execute(session):
        guard(col)
        existing = list(col.find({"namespace": NAMESPACE}, session=session))
        if existing and digest(existing) != digest(expected):
            raise ValueError("Conflicting version or contents")
        changed = bool(existing) if reset else not existing
        if apply and changed:
            if reset:
                result = col.delete_many(
                    {
                        "_id": {"$in": [x["_id"] for x in expected]},
                        "version": VERSION,
                        "namespace": NAMESPACE,
                    },
                    session=session,
                )
                if result.deleted_count != len(expected):
                    raise ValueError("Reset mismatch")
            else:
                col.insert_many(expected, session=session)
                verify(list(col.find({"namespace": NAMESPACE}, session=session)))
        return changed

    if not apply:
        return execute(None), expected[0]["counts"]
    with col.database.client.start_session() as session:
        changed = session.with_transaction(
            execute, write_concern=WriteConcern(w="majority")
        )
    found = list(col.find({"namespace": NAMESPACE}))
    if digest(found) != digest([] if reset else expected):
        raise ValueError("Verification failed")
    return changed, expected[0]["counts"]
