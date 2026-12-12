"""MongoDB Atlas connectivity verification and safe diagnostics."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import connections
from pymongo.errors import PyMongoError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class MongoStatus:
    connected: bool
    database_name: str
    is_replica_set: bool
    replica_set_name: str | None
    server_version: str | None
    host_summary: str
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "connected": self.connected,
            "database_name": self.database_name,
            "is_replica_set": self.is_replica_set,
            "replica_set_name": self.replica_set_name,
            "server_version": self.server_version,
            "host_summary": self.host_summary,
            "error": self.error,
        }


def mask_mongodb_uri(uri: str) -> str:
    """Return a sanitized host summary without exposing credentials."""
    if not uri:
        return "unconfigured"
    try:
        parsed = urlparse(uri)
        scheme = parsed.scheme or "mongodb"
        host = parsed.hostname or "unknown-host"
        port = f":{parsed.port}" if parsed.port else ""
        return f"{scheme}://{host}{port}"
    except Exception:
        return "configured"


def verify_mongodb_connection(alias: str = "default", timeout_ms: int = 5000) -> MongoStatus:
    """
    Verify connectivity to the configured MongoDB database via Django MongoDB Backend.
    Never exposes credentials in returned metadata or logs.
    """
    db_config = settings.DATABASES.get(alias, {})
    uri = db_config.get("HOST") or ""
    db_name = db_config.get("NAME") or ""
    host_summary = mask_mongodb_uri(uri)

    if db_config.get("ENGINE") != "django_mongodb_backend":
        raise ImproperlyConfigured(
            "Primary database ENGINE must be 'django_mongodb_backend'."
        )

    if not uri:
        return MongoStatus(
            connected=False,
            database_name=db_name,
            is_replica_set=False,
            replica_set_name=None,
            server_version=None,
            host_summary=host_summary,
            error="MONGODB_URI is not configured.",
        )

    if not db_name:
        return MongoStatus(
            connected=False,
            database_name=db_name,
            is_replica_set=False,
            replica_set_name=None,
            server_version=None,
            host_summary=host_summary,
            error="MONGODB_DATABASE is not configured.",
        )

    try:
        connection = connections[alias]
        connection.ensure_connection()
        client = connection.connection
        if client is None:
            raise PyMongoError("PyMongo client was not initialized.")

        # Ping and inspect topology (supports Atlas replica sets and local replica sets)
        admin_db = client.admin
        admin_db.command("ping")
        hello_info = admin_db.command("hello")
        build_info = admin_db.command("buildInfo")

        actual_db_name = connection.database.name
        if actual_db_name != db_name:
            raise ImproperlyConfigured(
                f"Configured database '{db_name}' does not match active database '{actual_db_name}'."
            )

        replica_set_name = hello_info.get("setName")
        return MongoStatus(
            connected=True,
            database_name=actual_db_name,
            is_replica_set=bool(replica_set_name),
            replica_set_name=replica_set_name,
            server_version=build_info.get("version"),
            host_summary=host_summary,
            error=None,
        )
    except (PyMongoError, ImproperlyConfigured, Exception) as exc:
        logger.warning("MongoDB connectivity check failed for %s (%s): %s", host_summary, db_name, exc)
        return MongoStatus(
            connected=False,
            database_name=db_name,
            is_replica_set=False,
            replica_set_name=None,
            server_version=None,
            host_summary=host_summary,
            error=str(exc),
        )
