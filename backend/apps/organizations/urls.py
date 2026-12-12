"""Organization and Branch URL routes under /api/v1/."""

from django.urls import path

from apps.organizations.views import (
    BranchDetailView,
    BranchListCreateView,
    BranchMembersView,
    OrganizationDetailView,
    OrganizationListCreateView,
)

urlpatterns = [
    path("organizations/", OrganizationListCreateView.as_view(), name="organizations-list-create"),
    path(
        "organizations/<str:organization_id>/",
        OrganizationDetailView.as_view(),
        name="organizations-detail",
    ),
    path("branches/", BranchListCreateView.as_view(), name="branches-list-create"),
    path("branches/<str:branch_id>/", BranchDetailView.as_view(), name="branches-detail"),
    path("branches/<str:branch_id>/members/", BranchMembersView.as_view(), name="branches-members"),
]
