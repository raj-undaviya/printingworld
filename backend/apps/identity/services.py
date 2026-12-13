"""Service layer for identity, RBAC seeding, user lifecycle, and password reset."""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone as dt_timezone
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId
from django.core.exceptions import ValidationError
from django.utils import timezone
from django_mongodb_backend.transaction import atomic
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.identity.constants import DEFAULT_ROLES, PERMISSION_DEFINITIONS
from apps.identity.models import (
    PasswordResetToken,
    Permission,
    RevokedToken,
    Role,
    User,
    UserBranchAccess,
)
from common.audit import record_audit_log
from common.models import AuditMetadata


def seed_default_rbac() -> dict[str, int]:
    """Idempotently seed canonical granular permissions and the 6 initial RBAC roles."""
    perms_created = 0
    for item in PERMISSION_DEFINITIONS:
        _, created = Permission.objects.get_or_create(
            code=item["code"],
            defaults={
                "name": item["name"],
                "module": item["module"],
                "description": item["description"],
                "is_system": True,
            },
        )
        if created:
            perms_created += 1

    roles_created = 0
    for role_def in DEFAULT_ROLES:
        _, created = Role.objects.get_or_create(
            code=role_def["code"],
            defaults={
                "name": role_def["name"],
                "description": role_def["description"],
                "permission_codes": list(role_def["permission_codes"]),
                "is_system": True,
                "is_active": True,
            },
        )
        if created:
            roles_created += 1

    return {
        "permissions_total": Permission.objects.count(),
        "permissions_created": perms_created,
        "roles_total": Role.objects.count(),
        "roles_created": roles_created,
    }


def validate_role_codes(role_codes: list[str]) -> list[str]:
    """Ensure all role codes exist and are active."""
    normalized = sorted({code.strip() for code in role_codes if code and code.strip()})
    if not normalized:
        return []
    existing = set(
        Role.objects.filter(code__in=normalized, is_active=True).values_list("code", flat=True)
    )
    missing = [code for code in normalized if code not in existing]
    if missing:
        raise ValidationError({"role_codes": f"Unknown or inactive role(s): {', '.join(missing)}"})
    return normalized


def validate_permission_codes(permission_codes: list[str]) -> list[str]:
    """Ensure all permission codes exist in the Permission registry."""
    normalized = sorted({code.strip() for code in permission_codes if code and code.strip()})
    if not normalized:
        return []
    existing = set(
        Permission.objects.filter(code__in=normalized).values_list("code", flat=True)
    )
    missing = [code for code in normalized if code not in existing]
    if missing:
        raise ValidationError(
            {"permission_codes": f"Unknown permission code(s): {', '.join(missing)}"}
        )
    return normalized


def create_user_account(
    *,
    email: str,
    password: str,
    first_name: str = "",
    last_name: str = "",
    phone: str = "",
    user_type: str = User.USER_TYPE_STAFF,
    organization_id: str = "",
    default_branch_id: str = "",
    role_codes: list[str] | None = None,
    direct_permissions: list[str] | None = None,
    branch_access: list[dict[str, Any]] | None = None,
    is_active: bool = True,
    actor: User | None = None,
    ip_address: str = "",
) -> User:
    """Create a user document with validated roles, permissions, and branch scopes."""
    validated_roles = validate_role_codes(role_codes or [])
    validated_perms = validate_permission_codes(direct_permissions or [])

    if user_type == User.USER_TYPE_STAFF and "admin" in validated_roles:
        is_staff = True
    else:
        is_staff = False

    embedded_branches = [
        UserBranchAccess(
            branch_id=str(item["branch_id"]),
            branch_code=item.get("branch_code", ""),
            access_level=item.get("access_level", "member"),
            is_default=bool(item.get("is_default", False)),
            assigned_at=timezone.now(),
        )
        for item in (branch_access or [])
    ]

    actor_id = str(actor.id) if actor and getattr(actor, "is_authenticated", False) else ""
    actor_email = str(actor.email) if actor and getattr(actor, "is_authenticated", False) else ""

    user = User.objects.create_user(
        email=email,
        password=password,
        first_name=first_name,
        last_name=last_name,
        phone=phone,
        user_type=user_type,
        organization_id=str(organization_id or ""),
        default_branch_id=str(default_branch_id or ""),
        role_codes=validated_roles,
        direct_permissions=validated_perms,
        branch_access=embedded_branches,
        is_active=is_active,
        is_staff=is_staff,
        audit=AuditMetadata(
            created_by_id=actor_id,
            created_by_email=actor_email,
            updated_by_id=actor_id,
            updated_by_email=actor_email,
            source="api",
        ),
    )

    record_audit_log(
        action="user.created",
        resource_type="user",
        resource_id=str(user.id),
        actor=actor,
        organization_id=user.organization_id,
        branch_id=user.default_branch_id,
        ip_address=ip_address,
        metadata={"email": user.email, "role_codes": validated_roles, "user_type": user_type},
    )
    return user


def update_user_account(
    user: User,
    *,
    validated_data: dict[str, Any],
    actor: User | None = None,
    ip_address: str = "",
) -> User:
    """Update user profile, role assignments, and branch access."""
    if "role_codes" in validated_data:
        user.role_codes = validate_role_codes(validated_data["role_codes"])
        user.is_staff = user.is_superuser or ("admin" in user.role_codes)

    if "direct_permissions" in validated_data:
        user.direct_permissions = validate_permission_codes(validated_data["direct_permissions"])

    if "branch_access" in validated_data:
        user.branch_access = [
            UserBranchAccess(
                branch_id=str(item["branch_id"]),
                branch_code=item.get("branch_code", ""),
                access_level=item.get("access_level", "member"),
                is_default=bool(item.get("is_default", False)),
                assigned_at=timezone.now(),
            )
            for item in validated_data["branch_access"]
        ]

    for field in (
        "first_name",
        "last_name",
        "phone",
        "user_type",
        "organization_id",
        "default_branch_id",
        "is_active",
    ):
        if field in validated_data:
            setattr(user, field, validated_data[field])

    actor_id = str(actor.id) if actor and getattr(actor, "is_authenticated", False) else ""
    actor_email = str(actor.email) if actor and getattr(actor, "is_authenticated", False) else ""
    if user.audit is None:
        user.audit = AuditMetadata(
            created_by_id=actor_id,
            created_by_email=actor_email,
            updated_by_id=actor_id,
            updated_by_email=actor_email,
        )
    else:
        user.audit.updated_by_id = actor_id
        user.audit.updated_by_email = actor_email

    user.save()

    record_audit_log(
        action="user.updated",
        resource_type="user",
        resource_id=str(user.id),
        actor=actor,
        organization_id=user.organization_id,
        branch_id=user.default_branch_id,
        ip_address=ip_address,
        metadata={"updated_fields": sorted(validated_data.keys())},
    )
    return user


def set_user_active_status(
    user: User,
    *,
    is_active: bool,
    actor: User | None = None,
    ip_address: str = "",
) -> User:
    """Activate or deactivate a user account with audit trail."""
    user.is_active = is_active
    user.save(update_fields=["is_active", "updated_at"])
    record_audit_log(
        action="user.activated" if is_active else "user.deactivated",
        resource_type="user",
        resource_id=str(user.id),
        actor=actor,
        organization_id=user.organization_id,
        ip_address=ip_address,
        metadata={"target_email": user.email, "is_active": is_active},
    )
    return user


def revoke_refresh_token(raw_refresh_token: str, *, actor: User | None = None, ip_address: str = "") -> None:
    """Revoke a JWT refresh token by recording its jti in MongoDB."""
    try:
        token = RefreshToken(raw_refresh_token)
    except TokenError as exc:
        raise ValidationError({"refresh": "Invalid or expired refresh token."}) from exc

    jti = str(token.get("jti", ""))
    user_id = str(token.get("user_id", ""))
    if not actor or str(actor.pk) != user_id or not jti:
        raise ValidationError({"refresh": "Invalid or expired refresh token."})
    exp_ts = token.get("exp")
    expires_at = (
        datetime.fromtimestamp(exp_ts, tz=dt_timezone.utc)
        if exp_ts
        else timezone.now() + timedelta(days=7)
    )

    if jti:
        RevokedToken.objects.get_or_create(
            jti=jti,
            defaults={
                "user_id": user_id,
                "token_type": "refresh",
                "expires_at": expires_at,
            },
        )
        record_audit_log(
            action="auth.logout",
            resource_type="user",
            resource_id=user_id,
            actor=actor,
            ip_address=ip_address,

        )


def is_token_revoked(jti: str) -> bool:
    """Return True if a token jti has been revoked."""
    return bool(jti) and RevokedToken.objects.filter(jti=str(jti)).exists()


def create_password_reset_request(email: str, *, ip_address: str = "") -> str | None:
    """
    Create a single-use hashed password reset token for an active user.
    Returns the raw token for email/notification dispatch (never stored in plain text).
    """
    normalized = email.strip().lower()
    user = User.objects.filter(email=normalized, is_active=True).first()
    if user is None:
        return None

    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    PasswordResetToken.objects.create(
        user_id=str(user.id),
        email=user.email,
        token_hash=token_hash,
        expires_at=timezone.now() + timedelta(hours=1),
    )
    record_audit_log(
        action="auth.password_reset_requested",
        resource_type="user",
        resource_id=str(user.id),
        actor=user,
        ip_address=ip_address,
    )
    return raw_token


@atomic
def confirm_password_reset(*, raw_token: str, new_password: str, ip_address: str = "") -> User:
    """Validate a reset token, update the user's password, and mark token used."""
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    reset_record = PasswordResetToken.objects.filter(
        token_hash=token_hash,
        used_at__isnull=True,
    ).first()

    if reset_record is None or reset_record.expires_at < timezone.now():
        raise ValidationError({"token": "Password reset token is invalid or has expired."})

    try:
        user_oid = ObjectId(reset_record.user_id)
    except (InvalidId, TypeError) as exc:
        raise ValidationError({"token": "Invalid reset user reference."}) from exc

    user = User.objects.filter(id=user_oid, is_active=True).first()
    if user is None:
        raise ValidationError({"token": "User account is unavailable."})

    user.set_password(new_password)
    user.save(update_fields=["password", "updated_at"])

    reset_record.used_at = timezone.now()
    reset_record.save(update_fields=["used_at", "updated_at"])

    record_audit_log(
        action="auth.password_reset_completed",
        resource_type="user",
        resource_id=str(user.id),
        actor=user,
        ip_address=ip_address,
    )
    return user
