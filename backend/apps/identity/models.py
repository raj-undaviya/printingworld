"""MongoDB document models for Identity, RBAC, and Token Lifecycle."""

from __future__ import annotations

import uuid

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone
from django_mongodb_backend.fields import (
    ArrayField,
    EmbeddedModelArrayField,
    EmbeddedModelField,
    ObjectIdAutoField,
)
from django_mongodb_backend.models import EmbeddedModel

from apps.identity.managers import UserManager
from common.models import AuditMetadata, TimeStampedModel


class Permission(TimeStampedModel):
    """Granular permission definition stored in MongoDB."""

    code = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=150)
    module = models.CharField(max_length=64)
    description = models.TextField(blank=True, default="")
    is_system = models.BooleanField(default=True)

    class Meta:
        db_table = "permissions"
        ordering = ["module", "code"]
        indexes = [
            models.Index(fields=["code"], name="perm_code_idx"),
            models.Index(fields=["module"], name="perm_module_idx"),
        ]

    def __str__(self) -> str:
        return self.code


class Role(TimeStampedModel):
    """RBAC Role document embedding its granted permission codes."""

    code = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, default="")
    permission_codes = ArrayField(
        models.CharField(max_length=100),
        default=list,
        blank=True,
    )
    is_system = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    audit = EmbeddedModelField(embedded_model=AuditMetadata, null=True, blank=True)

    class Meta:
        db_table = "roles"
        ordering = ["name"]
        indexes = [
            models.Index(fields=["code"], name="role_code_idx"),
            models.Index(fields=["is_active"], name="role_active_idx"),
            models.Index(fields=["permission_codes"], name="role_perm_codes_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"


class UserBranchAccess(EmbeddedModel):
    """Embedded branch membership and access scope inside a User document."""

    branch_id = models.CharField(max_length=64)
    branch_code = models.CharField(max_length=32, blank=True, default="")
    access_level = models.CharField(
        max_length=32,
        choices=[("manager", "Manager"), ("member", "Member"), ("viewer", "Viewer")],
        default="member",
    )
    is_default = models.BooleanField(default=False)
    assigned_at = models.DateTimeField(default=timezone.now)


class User(AbstractBaseUser, PermissionsMixin):
    """Custom MongoDB User document with stable identifiers and RBAC attributes."""

    USER_TYPE_STAFF = "staff"
    USER_TYPE_CUSTOMER = "customer"
    USER_TYPE_CHOICES = [
        (USER_TYPE_STAFF, "Staff"),
        (USER_TYPE_CUSTOMER, "Customer"),
    ]

    id = ObjectIdAutoField(primary_key=True)
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=80, blank=True, default="")
    last_name = models.CharField(max_length=80, blank=True, default="")
    phone = models.CharField(max_length=32, blank=True, default="")
    user_type = models.CharField(
        max_length=32,
        choices=USER_TYPE_CHOICES,
        default=USER_TYPE_STAFF,
    )

    organization_id = models.CharField(max_length=64, blank=True, default="")
    default_branch_id = models.CharField(max_length=64, blank=True, default="")
    role_codes = ArrayField(
        models.CharField(max_length=64),
        default=list,
        blank=True,
    )
    direct_permissions = ArrayField(
        models.CharField(max_length=100),
        default=list,
        blank=True,
    )
    branch_access = EmbeddedModelArrayField(
        embedded_model=UserBranchAccess,
        default=list,
        blank=True,
    )

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    audit = EmbeddedModelField(embedded_model=AuditMetadata, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    class Meta:
        db_table = "users"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["email"], name="user_email_idx"),
            models.Index(fields=["public_id"], name="user_public_id_idx"),
            models.Index(fields=["organization_id"], name="user_org_idx"),
            models.Index(fields=["role_codes"], name="user_roles_idx"),
            models.Index(fields=["is_active", "user_type"], name="user_active_type_idx"),
        ]

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip() or self.email

    def get_effective_permissions(self) -> set[str]:
        """Resolve all active granular permission codes for this user."""
        if not self.is_active:
            return set()
        if self.is_superuser:
            return set(Permission.objects.values_list("code", flat=True))

        granted: set[str] = set(self.direct_permissions or [])
        if self.role_codes:
            roles = Role.objects.filter(code__in=self.role_codes, is_active=True)
            for role in roles:
                granted.update(role.permission_codes or [])
        return granted

    def has_perm_code(self, code: str) -> bool:
        """Check whether user has a specific granular permission code."""
        if not self.is_active:
            return False
        if self.is_superuser:
            return True
        return code in self.get_effective_permissions()

    def has_branch_access(self, branch_id: str) -> bool:
        """Check whether user has access to a specific branch ID."""
        if not self.is_active:
            return False
        if self.is_superuser or self.has_perm_code("branches.manage"):
            return True
        target = str(branch_id)
        if self.default_branch_id == target:
            return True
        return any(entry.branch_id == target for entry in (self.branch_access or []))

    def __str__(self) -> str:
        return self.email


class RevokedToken(TimeStampedModel):
    """Stores revoked JWT token IDs (jti) in MongoDB for logout and rotation security."""

    jti = models.CharField(max_length=128, unique=True)
    user_id = models.CharField(max_length=64)
    token_type = models.CharField(max_length=32, default="refresh")
    expires_at = models.DateTimeField()

    class Meta:
        db_table = "revoked_tokens"
        indexes = [
            models.Index(fields=["jti"], name="revoked_jti_idx"),
            models.Index(fields=["user_id"], name="revoked_user_idx"),
            models.Index(fields=["expires_at"], name="revoked_exp_idx"),
        ]


class PasswordResetToken(TimeStampedModel):
    """Stores hashed single-use password reset tokens in MongoDB."""

    user_id = models.CharField(max_length=64)
    email = models.EmailField()
    token_hash = models.CharField(max_length=128, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "password_reset_tokens"
        indexes = [
            models.Index(fields=["token_hash"], name="pw_reset_hash_idx"),
            models.Index(fields=["user_id"], name="pw_reset_user_idx"),
            models.Index(fields=["expires_at"], name="pw_reset_exp_idx"),
        ]
