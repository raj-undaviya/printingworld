"""Exercise the shared scenario and destructive-operation guards without Atlas."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from common.demo import store
from common.demo.dashboard import dashboard
from common.demo.scenario import DAY, START, generate
from common.demo.verify import validate


def read(rows, **kwargs):
    return dashboard(rows, START, DAY, today=DAY, **kwargs)


def test_reference():
    r = read(generate())
    m = r["metrics"]
    assert [
        m[k]["value"]
        for k in (
            "revenue",
            "expenses",
            "gross",
            "net",
            "orders",
            "ar",
            "active",
            "utilization",
        )
    ] == [420000, 340000, 160000, 80000, 48, 62000, 6, 75]
    assert m["revenue"]["comparison"] == 350000
    assert (
        sum(r["sales"]["series"])
        == sum(r["sales"]["channels"].values())
        == sum(r["sales"]["verticals"].values())
        == 420000
    )
    assert sum(r["sales"]["stages"].values()) == 48
    t = r["target"]
    assert (t["actual"], t["achievement"], t["remaining"], t["days"], t["pace"]) == (
        740000,
        7.4,
        9260000,
        353,
        797388.89,
    )
    p = r["operations"]
    assert p["fleet"]["Printing"] == m["active"]["value"]
    assert sum(x["kg"] for x in p["stock"]) == 40
    assert sum(x["spools"] for x in p["stock"]) == 30
    assert all(
        x["reserved"] + x["internal"] + x["sellable"] == x["kg"] for x in p["stock"]
    )


def test_filters():
    rows = generate()
    r = read(rows)
    assert (
        sum(
            read(rows, vertical=v)["metrics"]["revenue"]["value"]
            for v in ["Printing", "Filament"]
        )
        == 420000
    )
    empty = read(rows, vertical="Filament", channel="Custom orders", compare=False)
    assert empty["metrics"]["revenue"]["value"] == 0
    assert empty["metrics"]["net"]["value"] is None
    assert empty["prior"] is None
    assert empty["target"] == r["target"] and empty["operations"] == r["operations"]
    live = read(None)
    assert live["sales"] is live["operations"] is live["target"]["actual"] is None
    assert all(
        x["source"] == "live" and x["value"] is None for x in live["metrics"].values()
    )


def test_links():
    rows = generate(12, 17)
    validate(rows)
    rows["payments"][0]["invoice"] = "missing"
    with pytest.raises(ValueError):
        validate(rows)


@pytest.mark.parametrize(
    "db", ["printingworld_dev", "printingworld_test", "production"]
)
def test_reject_other_targets(monkeypatch, db):
    monkeypatch.setattr(store, "enabled", lambda: True)
    with pytest.raises(ValueError):
        store.guard(SimpleNamespace(full_name=db + ".erp_demo"))


def test_production_disabled(settings, monkeypatch):
    settings.SETTINGS_MODULE = "config.settings.prod"
    monkeypatch.setenv("DJANGO_SETTINGS_MODULE", "config.settings.prod")
    assert not store.enabled()
    with pytest.raises(ValueError):
        store.collection()
    with pytest.raises(CommandError):
        call_command("reset_erp_demo", apply=True)


def test_repeat_and_reset_safety(monkeypatch):
    monkeypatch.setattr(store.timezone, "localdate", lambda: DAY)
    docs = store.prepare(252, 250)
    col = Mock()
    monkeypatch.setattr(store, "collection", lambda: col)
    monkeypatch.setattr(store, "guard", lambda c: None)
    col.find.return_value = docs
    assert store.verify(docs)["version"] == store.VERSION
    for reset in (False, True):
        assert (
            store.manage(apply=False, reset=reset, seed=252, customers=250)[0] is reset
        )
    docs[0]["version"] = "unknown"
    with pytest.raises(ValueError):
        store.verify(docs)
    with pytest.raises(ValueError):
        store.manage(apply=False, reset=True, seed=252, customers=250)
    col.delete_many.assert_not_called()
    col.insert_many.assert_not_called()
