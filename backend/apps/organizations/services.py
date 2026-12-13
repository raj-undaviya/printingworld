"""Service layer for Organization and Branch operations."""

from __future__ import annotations

from typing import Any

from bson import ObjectId
from bson.errors import InvalidId
from django.core.exceptions import ValidationError

from apps.identity.models import User, UserBranchAccess
from apps.organizations.models import Address, Branch, BranchCapabilities, Organization, TaxRegistration
from common.audit import record_audit_log
from common.models import AuditMetadata


def _build_audit(actor: Any, existing: AuditMetadata | None = None) -> AuditMetadata:
    actor_id = str(actor.id) if actor and getattr(actor, "is_authenticated", False) else ""
    actor_email = str(actor.email) if actor and getattr(actor, "is_authenticated", False) else ""
    if existing is None:
        return AuditMetadata(
            created_by_id=actor_id,
            created_by_email=actor_email,
            updated_by_id=actor_id,
            updated_by_email=actor_email,
            source="api",
        )
    existing.updated_by_id = actor_id
    existing.updated_by_email = actor_email
    return existing


def create_organization(*, validated_data: dict[str, Any], actor: Any = None, ip_address: str = "") -> Organization:
    data = dict(validated_data)
    address_data = data.pop("address", None)
    tax_data = data.pop("tax_registration", None)

    org = Organization.objects.create(
        **data,
        address=Address(**address_data) if address_data else Address(),
        tax_registration=None if "tax_registration" in validated_data and tax_data is None else TaxRegistration(**(tax_data or {})),
        audit=_build_audit(actor),
    )

    record_audit_log(
        action="organization.created",
        resource_type="organization",
        resource_id=str(org.id),
        actor=actor,
        organization_id=str(org.id),
        ip_address=ip_address,
        metadata={"code": org.code, "name": org.name},
    )
    return org


def update_organization(
    org: Organization,
    *,
    validated_data: dict[str, Any],
    actor: Any = None,
    ip_address: str = "",
) -> Organization:
    data = dict(validated_data)
    address_data = data.pop("address", None)
    tax_data = data.pop("tax_registration", None)

    for field, value in data.items():
        setattr(org, field, value)

    if address_data is not None:
        org.address = Address(**address_data)
    if tax_data is not None:
        org.tax_registration = TaxRegistration(**tax_data)

    org.audit = _build_audit(actor, org.audit)
    org.save()

    record_audit_log(
        action="organization.updated",
        resource_type="organization",
        resource_id=str(org.id),
        actor=actor,
        organization_id=str(org.id),
        ip_address=ip_address,
        metadata={"updated_fields": sorted(validated_data.keys())},
    )
    return org


def create_branch(*, validated_data: dict[str, Any], actor: Any = None, ip_address: str = "") -> Branch:
    data = dict(validated_data)
    org_id = data.pop("organization_id")
    try:
        org = Organization.objects.get(id=ObjectId(str(org_id)))
    except (InvalidId, TypeError, Organization.DoesNotExist) as exc:
        raise ValidationError({"organization_id": "Referenced organization does not exist."}) from exc

    address_data = data.pop("address", None)
    capabilities_data = data.pop("capabilities", None)

    branch = Branch.objects.create(
        organization=org,
        **data,
        address=Address(**address_data) if address_data else Address(),
        capabilities=(
            None if "capabilities" in validated_data and capabilities_data is None else BranchCapabilities(**(capabilities_data or {}))
        ),
        audit=_build_audit(actor),
    )

    record_audit_log(
        action="branch.created",
        resource_type="branch",
        resource_id=str(branch.id),
        actor=actor,
        organization_id=str(org.id),
        branch_id=str(branch.id),
        ip_address=ip_address,
        metadata={"code": branch.code, "name": branch.name, "status": branch.status},
    )
    return branch


def update_branch(
    branch: Branch,
    *,
    validated_data: dict[str, Any],
    actor: Any = None,
    ip_address: str = "",
) -> Branch:
    data = dict(validated_data)
    address_data = data.pop("address", None)
    capabilities_data = data.pop("capabilities", None)

    for field, value in data.items():
        setattr(branch, field, value)

    if address_data is not None:
        branch.address = Address(**address_data)
    if capabilities_data is not None:
        branch.capabilities = BranchCapabilities(**capabilities_data)

    branch.audit = _build_audit(actor, branch.audit)
    branch.save()

    record_audit_log(
        action="branch.updated",
        resource_type="branch",
        resource_id=str(branch.id),
        actor=actor,
        organization_id=str(branch.organization_id),
        branch_id=str(branch.id),
        ip_address=ip_address,
        metadata={"updated_fields": sorted(validated_data.keys()), "status": branch.status},
    )
    return branch


def assign_user_to_branch(
    *,
    branch: Branch,
    user: User,
    access_level: str = "member",
    is_default: bool = False,
    actor: Any = None,
    ip_address: str = "",
) -> User:
    """Grant or update branch-specific access on a user document."""
    branch_id_str = str(branch.id)
    existing_entries = [
        entry for entry in (user.branch_access or []) if entry.branch_id != branch_id_str
    ]
    existing_entries.append(
        UserBranchAccess(
            branch_id=branch_id_str,
            branch_code=branch.code,
            access_level=access_level,
            is_default=is_default,
        )
    )
    user.branch_access = existing_entries
    if is_default or not user.default_branch_id:
        user.default_branch_id = branch_id_str
    if not user.organization_id:
        user.organization_id = str(branch.organization_id)
    user.save()

    record_audit_log(
        action="branch.member_assigned",
        resource_type="branch",
        resource_id=branch_id_str,
        actor=actor,
        organization_id=str(branch.organization_id),
        branch_id=branch_id_str,
        ip_address=ip_address,
        metadata={"user_id": str(user.id), "email": user.email, "access_level": access_level},
    )
    return user
