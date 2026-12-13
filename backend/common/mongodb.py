"""Bounded readiness probe. Never return driver diagnostics to public callers."""

import logging
from dataclasses import dataclass

from django.db import connections
from pymongo import timeout

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class MongoStatus:
    connected: bool

    def to_dict(self):
        return {"connected": self.connected}


def verify_mongodb_connection(alias="default", timeout_ms=5000):
    connection = connections[alias]
    config = connection.settings_dict
    if not config.get("HOST") or not config.get("NAME"):
        return MongoStatus(False)
    try:
        with timeout(timeout_ms / 1000):
            connection.ensure_connection()
            db = connection.database
            if db.name != config["NAME"]:
                return MongoStatus(False)
            db.command("ping")
            # A ping alone does not establish read access to the application database.
            db["roles"].find_one({}, {"_id": 1})
        return MongoStatus(True)
    except Exception:  # noqa: BLE001 - public diagnostics must fail closed even on driver setup errors
        logger.warning("Database readiness probe failed")
        return MongoStatus(False)
