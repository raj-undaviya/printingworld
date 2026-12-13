"""API views for Organization and Branch management with branch-level access checks."""

from __future__ import annotations

from bson import ObjectId
from bson.errors import InvalidId
from django.http import Http404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.identity.models import User
from apps.identity.serializers import UserSummarySerializer
from apps.organizations.models import Branch, Organization
from apps.organizations.serializers import (
    BranchMemberAssignSerializer,
    BranchSerializer,
    OrganizationSerializer,
)
from apps.organizations.services import (
    assign_user_to_branch,
    create_branch,
    create_organization,
    update_branch,
    update_organization,
)
from common.audit import get_client_ip
from common.pagination import StandardResultsSetPagination
from common.permissions import HasPermission
from common.scope import organization_scope, require_delegation, require_organization


def _get_doc_by_id(model, raw_id: str):
    try:
        oid = ObjectId(str(raw_id))
    except (InvalidId, TypeError) as exc:
        raise Http404("Invalid identifier.") from exc
    doc = model.objects.filter(id=oid).first()
    if doc is None:
        raise Http404(f"{model.__name__} not found.")
    return doc


class OrganizationListCreateView(APIView):
    """List organizations or create an organization profile."""

    permission_classes = [IsAuthenticated, HasPermission]
    required_permission_map = {
        "GET": "organizations.view",
        "POST": "organizations.manage",
    }

    @extend_schema(
        tags=["Organizations"],
        summary="List organizations",
        responses={200: OrganizationSerializer(many=True)},
    )
    def get(self, request):
        queryset = Organization.objects.all()
        scope = organization_scope(request.user)
        if scope:
            queryset = queryset.filter(pk=ObjectId(scope))
        return Response(OrganizationSerializer(queryset, many=True).data, status=status.HTTP_200_OK)

    @extend_schema(
        tags=["Organizations"],
        summary="Create organization",
        request=OrganizationSerializer,
        responses={201: OrganizationSerializer},
    )
    def post(self, request):
        serializer = OrganizationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if organization_scope(request.user):
            raise PermissionDenied()
        org = create_organization(
            validated_data=serializer.validated_data,
            actor=request.user,
            ip_address=get_client_ip(request),
        )
        return Response(OrganizationSerializer(org).data, status=status.HTTP_201_CREATED)


class OrganizationDetailView(APIView):
    """Retrieve or update an organization profile."""

    permission_classes = [IsAuthenticated, HasPermission]
    required_permission_map = {
        "GET": "organizations.view",
        "PATCH": "organizations.manage",
    }

    @extend_schema(
        tags=["Organizations"],
        summary="Get organization profile",
        responses={200: OrganizationSerializer},
    )
    def get(self, request, organization_id: str):
        require_organization(request.user, organization_id)
        org = _get_doc_by_id(Organization, organization_id)
        return Response(OrganizationSerializer(org).data, status=status.HTTP_200_OK)

    @extend_schema(
        tags=["Organizations"],
        summary="Update organization profile",
        request=OrganizationSerializer,
        responses={200: OrganizationSerializer},
    )
    def patch(self, request, organization_id: str):
        require_organization(request.user, organization_id)
        org = _get_doc_by_id(Organization, organization_id)
        serializer = OrganizationSerializer(org, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = update_organization(
            org,
            validated_data=serializer.validated_data,
            actor=request.user,
            ip_address=get_client_ip(request),
        )
        return Response(OrganizationSerializer(updated).data, status=status.HTTP_200_OK)


class BranchListCreateView(APIView):
    """List accessible branches or create a new branch."""

    permission_classes = [IsAuthenticated, HasPermission]
    required_permission_map = {
        "GET": "branches.view",
        "POST": "branches.manage",
    }

    @extend_schema(
        tags=["Branches"],
        summary="List branches accessible to the current user",
        responses={200: BranchSerializer(many=True)},
    )
    def get(self, request):
        queryset = Branch.objects.all()
        scope = organization_scope(request.user)
        if scope:
            queryset = queryset.filter(organization_id=ObjectId(scope))
        branch_status = request.query_params.get("status")
        if branch_status:
            queryset = queryset.filter(status=branch_status)

        # Scope branches if user does not hold branches.manage / superuser
        user = request.user
        if not (user.is_superuser or user.has_perm_code("branches.manage")):
            allowed_ids = {
                entry.branch_id for entry in (user.branch_access or []) if entry.branch_id
            }
            if user.default_branch_id:
                allowed_ids.add(user.default_branch_id)
            valid_oids = []
            for bid in allowed_ids:
                try:
                    valid_oids.append(ObjectId(bid))
                except (InvalidId, TypeError):
                    continue
            queryset = queryset.filter(id__in=valid_oids) if valid_oids else Branch.objects.none()

        paginator = StandardResultsSetPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        return paginator.get_paginated_response(BranchSerializer(page, many=True).data)

    @extend_schema(
        tags=["Branches"],
        summary="Create branch",
        request=BranchSerializer,
        responses={201: BranchSerializer},
    )
    def post(self, request):
        serializer = BranchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        require_organization(request.user, serializer.validated_data["organization_id"])
        branch = create_branch(
            validated_data=serializer.validated_data,
            actor=request.user,
            ip_address=get_client_ip(request),
        )
        return Response(BranchSerializer(branch).data, status=status.HTTP_201_CREATED)


class BranchDetailView(APIView):
    """Retrieve or update a branch while enforcing branch-level access."""

    permission_classes = [IsAuthenticated, HasPermission]
    required_permission_map = {
        "GET": "branches.view",
        "PATCH": "branches.manage",
    }

    @extend_schema(tags=["Branches"], summary="Get branch details", responses={200: BranchSerializer})
    def get(self, request, branch_id: str):
        branch = _get_doc_by_id(Branch, branch_id)
        require_organization(request.user, branch.organization_id)
        if not request.user.has_branch_access(str(branch.id)):
            raise PermissionDenied("You do not have access to this branch.")
        return Response(BranchSerializer(branch).data, status=status.HTTP_200_OK)

    @extend_schema(
        tags=["Branches"],
        summary="Update branch",
        request=BranchSerializer,
        responses={200: BranchSerializer},
    )
    def patch(self, request, branch_id: str):
        branch = _get_doc_by_id(Branch, branch_id)
        require_organization(request.user, branch.organization_id)
        serializer = BranchSerializer(branch, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        if serializer.validated_data.get("organization_id", branch.organization_id) != branch.organization_id:
            raise PermissionDenied()
        updated = update_branch(
            branch,
            validated_data=serializer.validated_data,
            actor=request.user,
            ip_address=get_client_ip(request),
        )
        return Response(BranchSerializer(updated).data, status=status.HTTP_200_OK)


class BranchMembersView(APIView):
    """List users assigned to a branch or assign a user to a branch."""

    permission_classes = [IsAuthenticated, HasPermission]
    required_permission_map = {
        "GET": "branches.view",
        "POST": "branches.manage",
    }

    @extend_schema(
        tags=["Branches"],
        summary="List branch members",
        responses={200: UserSummarySerializer(many=True)},
    )
    def get(self, request, branch_id: str):
        branch = _get_doc_by_id(Branch, branch_id)
        require_organization(request.user, branch.organization_id)
        if not request.user.has_branch_access(str(branch.id)):
            raise PermissionDenied("You do not have access to this branch.")

        users = User.objects.filter(organization_id=str(branch.organization_id), branch_access__branch_id=str(branch.id))
        return Response(UserSummarySerializer(users, many=True).data, status=status.HTTP_200_OK)

    @extend_schema(
        tags=["Branches"],
        summary="Assign user to branch",
        request=BranchMemberAssignSerializer,
        responses={200: UserSummarySerializer},
    )
    def post(self, request, branch_id: str):
        branch = _get_doc_by_id(Branch, branch_id)
        require_organization(request.user, branch.organization_id)
        serializer = BranchMemberAssignSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        target_user = _get_doc_by_id(User, serializer.validated_data["user_id"])

        if target_user.organization_id != str(branch.organization_id):
            raise PermissionDenied()
        require_delegation(request.user, {}, target_user)
        if target_user.user_type != "staff" or not request.user.has_perm_code("users.update"):
            raise PermissionDenied()
        updated_user = assign_user_to_branch(
            branch=branch,
            user=target_user,
            access_level=serializer.validated_data["access_level"],
            is_default=serializer.validated_data["is_default"],
            actor=request.user,
            ip_address=get_client_ip(request),
        )
        return Response(UserSummarySerializer(updated_user).data, status=status.HTTP_200_OK)
