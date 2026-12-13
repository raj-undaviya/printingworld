"""Granular permission classes enforced on backend API views."""

from __future__ import annotations

from typing import Iterable

from rest_framework.permissions import BasePermission


class HasPermission(BasePermission):
    """
    Checks granular permission codes declared on a DRF view via:
    - `required_permission = "users.view"` (single code)
    - `required_permissions = ("users.view", ...)` (all required)
    - `required_permission_map = {"GET": "users.view", "POST": "users.create"}`
    """

    message = "You do not have the required permission to perform this action."

    def has_permission(self, request, view) -> bool:
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated or not user.is_active:
            return False

        if user.user_type != "staff":
            return False
        if getattr(user, "is_superuser", False):
            return True

        required = self._get_required_permissions(request, view)
        if not required:
            return True

        return all(user.has_perm_code(code) for code in required)

    @staticmethod
    def _get_required_permissions(request, view) -> tuple[str, ...]:
        perm_map = getattr(view, "required_permission_map", None)
        if isinstance(perm_map, dict) and request.method in perm_map:
            mapped = perm_map[request.method]
            if isinstance(mapped, str):
                return (mapped,)
            return tuple(mapped)

        single = getattr(view, "required_permission", None)
        if isinstance(single, str) and single:
            return (single,)

        multiple: Iterable[str] | None = getattr(view, "required_permissions", None)
        if multiple:
            return tuple(multiple)

        return ()


def require_permission(*permission_codes: str) -> type[BasePermission]:
    """Factory returning a DRF permission class enforcing one or more permission codes."""

    class _PermissionCheck(BasePermission):
        message = f"Missing required permission(s): {', '.join(permission_codes)}."

        def has_permission(self, request, view) -> bool:
            user = getattr(request, "user", None)
            if not user or not user.is_authenticated or not user.is_active:
                return False
            if getattr(user, "is_superuser", False):
                return True
            return all(user.has_perm_code(code) for code in permission_codes)

    _PermissionCheck.__name__ = f"Require_{'_'.join(c.replace('.', '_') for c in permission_codes)}"
    return _PermissionCheck
