"""Staff dashboard boundary. No client database, tenant, or connection parameters."""

from datetime import date, timedelta

from bson import ObjectId
from django.utils import timezone
from django.utils.cache import patch_cache_control
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.organizations.models import Branch, Organization
from common.demo import store
from common.demo.dashboard import dashboard
from common.demo.scenario import CHANNELS, DAY
from common.scope import require_organization


class DashboardQuery(serializers.Serializer):
    branch = serializers.RegexField(r"^[a-f0-9]{24}$")
    mode = serializers.ChoiceField(choices=["live", "demo"], default="live")
    start = serializers.DateField()
    end = serializers.DateField()
    vertical = serializers.ChoiceField(
        choices=["All", "Printing", "Filament"], default="All"
    )
    channel = serializers.ChoiceField(choices=["All", *CHANNELS], default="All")
    compare = serializers.BooleanField(default=True)

    def validate(self, data):
        if set(self.initial_data) - set(self.fields) or any(
            len(self.initial_data.getlist(k)) != 1
            for k in self.initial_data
            if hasattr(self.initial_data, "getlist")
        ):
            raise ValidationError("Unexpected dashboard parameter.")
        start, end = data["start"], data["end"]
        if (
            start < date(2000, 1, 1)
            or start > end
            or end > timezone.localdate()
            or end - start > timedelta(days=2195)
        ):
            raise ValidationError("Invalid reporting period.")
        return data


class MetricResponse(serializers.Serializer):
    value = serializers.FloatField(allow_null=True)
    comparison = serializers.FloatField(allow_null=True)
    availability = serializers.ChoiceField(choices=["available", "unavailable"])
    scope = serializers.CharField()
    period = serializers.ListField(child=serializers.DateField())
    source = serializers.CharField()
    unit = serializers.CharField()
    updated = serializers.DateField(allow_null=True)


class DashboardResponse(serializers.Serializer):
    mode = serializers.CharField()
    demoAllowed = serializers.BooleanField()
    asOf = serializers.DateField()
    prior = serializers.ListField(child=serializers.DateField(), allow_null=True)
    metrics = serializers.DictField(child=MetricResponse())
    target = serializers.DictField(allow_null=True)
    sales = serializers.DictField(allow_null=True)
    operations = serializers.DictField(allow_null=True)
    scope = serializers.DictField()


def authorize(user, branch_id):
    grants = {
        "branches.view",
        "orders.view",
        "production.view",
        "inventory.view",
        "accounting.view",
    }
    if (
        not user.is_active
        or user.user_type != "staff"
        or not (
            user.is_superuser
            or (
                "admin" in user.role_codes
                and grants <= user.get_effective_permissions()
            )
        )
    ):
        raise PermissionDenied()
    branch = Branch.objects.filter(pk=ObjectId(branch_id), status="active").first()
    if not branch:
        raise PermissionDenied()
    require_organization(user, branch.organization_id)
    if not user.has_branch_access(branch_id):
        raise PermissionDenied()
    org = Organization.objects.filter(pk=branch.organization_id, is_active=True).first()
    if not org:
        raise PermissionDenied()
    return org, branch


class DashboardView(APIView):
    permission_classes = (IsAuthenticated,)

    def finalize_response(self, *args, **kwargs):
        response = super().finalize_response(*args, **kwargs)
        patch_cache_control(response, private=True, no_store=True)
        return response

    @extend_schema(parameters=[DashboardQuery], responses=DashboardResponse)
    def get(self, request):
        query = DashboardQuery(data=request.query_params)
        query.is_valid(raise_exception=True)
        params = dict(query.validated_data)
        demo = params.pop("mode") == "demo"
        if demo and not store.enabled():
            raise PermissionDenied()
        org, branch = authorize(request.user, params.pop("branch"))
        allowed = store.enabled() and org.code == "PW" and branch.code == "PW-HQ"
        if demo and not allowed:
            raise PermissionDenied()
        if demo and params["end"] > DAY:
            raise ValidationError("Date after demo snapshot.")
        try:
            rows = store.load() if demo else None
            result = dashboard(
                rows, **params, today=timezone.localdate(), show_goal=org.code == "PW"
            )
        except Exception:  # noqa: BLE001 - never include driver details in a debug response
            return Response({"detail": "Dashboard source unavailable."}, status=503)
        return Response(
            dict(
                result,
                demoAllowed=allowed,
                scope={
                    "branch": str(branch.pk),
                    "organization": str(org.pk),
                    "vertical": params["vertical"],
                    "channel": params["channel"],
                },
            )
        )
