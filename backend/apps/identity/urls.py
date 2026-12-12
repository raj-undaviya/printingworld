"""User and RBAC management URL routes under /api/v1/."""

from django.urls import path

from apps.identity.views import (
    PermissionListView,
    RoleDetailView,
    RoleListCreateView,
    UserDetailView,
    UserListCreateView,
    UserStatusView,
)

urlpatterns = [
    path("users/", UserListCreateView.as_view(), name="users-list-create"),
    path("users/<str:user_id>/", UserDetailView.as_view(), name="users-detail"),
    path("users/<str:user_id>/status/", UserStatusView.as_view(), name="users-status"),
    path("roles/", RoleListCreateView.as_view(), name="roles-list-create"),
    path("roles/<str:role_id>/", RoleDetailView.as_view(), name="roles-detail"),
    path("permissions/", PermissionListView.as_view(), name="permissions-list"),
]
