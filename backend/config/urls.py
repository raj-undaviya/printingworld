"""Root URL configuration for PrintingWorld ERP."""

from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

from common.dashboard import DashboardView
from common.views import HealthCheckView

urlpatterns = [
    path("admin/", admin.site.urls),
    # API v1
    path("api/v1/dashboard/", DashboardView.as_view(), name="dashboard"),
    path("api/v1/health/", HealthCheckView.as_view(), name="api-health"),
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="api-schema"),
    path(
        "api/v1/docs/",
        SpectacularSwaggerView.as_view(url_name="api-schema"),
        name="api-docs",
    ),
    path(
        "api/v1/redoc/",
        SpectacularRedocView.as_view(url_name="api-schema"),
        name="api-redoc",
    ),
    path("api/v1/auth/", include("apps.identity.urls_auth")),
    path("api/v1/", include("apps.identity.urls")),
    path("api/v1/", include("apps.organizations.urls")),
]
