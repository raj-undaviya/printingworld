"""Audit logging service helpers."""

from __future__ import annotations

import logging
from typing import Any

from common.models import AuditLog

logger = logging.getLogger(__name__)


def get_client_ip(request: Any) -> str:
    """Extract client IP safely from request headers."""
    if request is None:
        return ""
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return str(request.META.get("REMOTE_ADDR", "") or "")


def record_audit_log(
    *,
    action: str,
    resource_type: str,
    resource_id: str = "",
    actor: Any = None,
    organization_id: str = "",
    branch_id: str = "",
    status: str = "success",
    ip_address: str = "",
    metadata: dict[str, Any] | None = None,
) -> AuditLog | None:
    """Persist an audit log entry in MongoDB."""
    actor_id = ""
    actor_email = ""
    if actor is not None and getattr(actor, "is_authenticated", False):
        actor_id = str(getattr(actor, "id", "") or "")
        actor_email = str(getattr(actor, "email", "") or "")

    try:
        return AuditLog.objects.create(
            actor_id=actor_id,
            actor_email=actor_email,
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id or ""),
            organization_id=str(organization_id or ""),
            branch_id=str(branch_id or ""),
            status=status,
            ip_address=ip_address,
            metadata=metadata or {},
        )
    except Exception:
        logger.exception("Failed to write audit log for action=%s", action)
        return None
