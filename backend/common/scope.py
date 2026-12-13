"""Tenant checks shared by staff APIs. Only unassigned superusers are global."""

from bson import ObjectId
from rest_framework.exceptions import PermissionDenied


def organization_scope(user):
    if user.user_type != "staff":
        raise PermissionDenied()
    if not user.organization_id and user.is_superuser:
        return None
    if not ObjectId.is_valid(user.organization_id):
        raise PermissionDenied()
    return user.organization_id


def require_organization(user, organization_id):
    scope = organization_scope(user)
    if scope and scope != str(organization_id):
        raise PermissionDenied()


def validate_memberships(actor, data, target=None):
    from apps.organizations.models import Branch, Organization

    organization = data.get("organization_id", getattr(target, "organization_id", ""))
    require_organization(actor, organization)
    if target and organization != target.organization_id:
        raise PermissionDenied("Organization transfer requires a separate workflow.")
    if organization and (
        not ObjectId.is_valid(organization)
        or not Organization.objects.filter(pk=ObjectId(organization)).exists()
    ):
        raise PermissionDenied()
    ids = {entry["branch_id"] for entry in data.get("branch_access", [])}
    default = data.get("default_branch_id", getattr(target, "default_branch_id", ""))
    if default:
        ids.add(default)
    for key in ids:
        if not (
            ObjectId.is_valid(key)
            and ObjectId.is_valid(organization)
            and actor.has_branch_access(key)
            and Branch.objects.filter(
                pk=ObjectId(key), organization_id=ObjectId(organization)
            ).exists()
        ):
            raise PermissionDenied()


def require_delegation(actor, data, target=None):
    """Organization administrators may delegate ordinary, scoped work only."""
    from apps.identity.models import Role

    scope = organization_scope(actor)
    if target and (target.pk == actor.pk or target.is_superuser):
        raise PermissionDenied()
    if target:
        require_organization(actor, target.organization_id)
        if data.get("user_type", target.user_type) != target.user_type:
            raise PermissionDenied()
    if not data.get("organization_id", getattr(target, "organization_id", "")):
        raise PermissionDenied()
    roles = set(data.get("role_codes", getattr(target, "role_codes", [])))
    direct = set(
        data.get("direct_permissions", getattr(target, "direct_permissions", []))
    )
    audience = data.get("user_type", getattr(target, "user_type", "staff"))
    if audience == "customer":
        if data.get("branch_access") or data.get("default_branch_id"):
            raise PermissionDenied()
        if roles - {"customer"} or any(not p.startswith("portal.") for p in direct):
            raise PermissionDenied()
    elif "customer" in roles:
        raise PermissionDenied()
    if scope is None:
        return
    if not actor.is_superuser and "admin" not in actor.role_codes:
        raise PermissionDenied()
    # Check both the existing and proposed grants, including inactive roles.
    if target:
        roles.update(target.role_codes or [])
        direct.update(target.direct_permissions or [])
    if "admin" in roles:
        raise PermissionDenied()
    for role in Role.objects.filter(code__in=list(roles)) if roles else []:
        direct.update(role.permission_codes or [])
    if any(
        p.startswith(("roles.", "users."))
        or p in {"organizations.manage", "branches.manage"}
        for p in direct
    ):
        raise PermissionDenied()
    if not direct.issubset(actor.get_effective_permissions()):
        raise PermissionDenied()
