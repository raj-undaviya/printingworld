"""API views for authentication, user management, roles, and permissions."""

from __future__ import annotations

from bson import ObjectId
from bson.errors import InvalidId
from django.http import Http404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.identity.models import Permission, Role, User
from apps.identity.serializers import (
    CustomTokenObtainPairSerializer,
    LogoutSerializer,
    MongoTokenRefreshSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    PermissionSerializer,
    RoleSerializer,
    UserCreateSerializer,
    UserStatusSerializer,
    UserSummarySerializer,
    UserUpdateSerializer,
)
from apps.identity.services import (
    confirm_password_reset,
    create_password_reset_request,
    create_user_account,
    revoke_refresh_token,
    set_user_active_status,
    update_user_account,
)
from common.audit import get_client_ip, record_audit_log
from common.pagination import StandardResultsSetPagination
from common.permissions import HasPermission
from common.scope import (
    organization_scope,
    require_delegation,
    require_organization,
    validate_memberships,
)
from common.throttling import AuthThrottle


def _get_object_by_id(model, raw_id: str):
    try:
        oid = ObjectId(str(raw_id))
    except (InvalidId, TypeError) as exc:
        raise Http404("Invalid identifier.") from exc
    obj = model.objects.filter(id=oid).first()
    if obj is None:
        raise Http404(f"{model.__name__} not found.")
    return obj


class LoginView(TokenObtainPairView):
    """Authenticate user with email & password and issue JWT access/refresh tokens."""

    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]
    auth_scope = "LOGIN"
    authentication_classes = []
    serializer_class = CustomTokenObtainPairSerializer

    @extend_schema(tags=["Authentication"], summary="Obtain JWT token pair")
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code == status.HTTP_200_OK:
            user_data = response.data.get("user", {})
            record_audit_log(
                action="auth.login",
                resource_type="user",
                resource_id=str(user_data.get("id", "")),
                ip_address=get_client_ip(request),
                metadata={"email": user_data.get("email", "")},
            )
        return response


class RefreshTokenView(TokenRefreshView):
    """Refresh JWT access token and rotate refresh token."""

    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]
    auth_scope = "REFRESH"
    authentication_classes = []
    serializer_class = MongoTokenRefreshSerializer

    @extend_schema(tags=["Authentication"], summary="Refresh JWT access token")
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class LogoutView(APIView):
    """Revoke the caller's refresh token."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Authentication"],
        summary="Logout and revoke refresh token",
        request=LogoutSerializer,
        responses={200: dict},
    )
    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        revoke_refresh_token(
            serializer.validated_data["refresh"],
            actor=request.user,
            ip_address=get_client_ip(request),
        )
        return Response({"detail": "Successfully logged out."}, status=status.HTTP_200_OK)


class CurrentUserView(APIView):
    """Return the currently authenticated user's profile, roles, and effective permissions."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Authentication"],
        summary="Get current authenticated user",
        responses={200: UserSummarySerializer},
    )
    def get(self, request):
        return Response(UserSummarySerializer(request.user).data, status=status.HTTP_200_OK)


class PasswordResetRequestView(APIView):
    """Initiate a password reset flow (foundation)."""

    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]
    auth_scope = "RECOVERY"
    authentication_classes = []

    @extend_schema(
        tags=["Authentication"],
        summary="Request password reset token",
        request=PasswordResetRequestSerializer,
        responses={200: dict},
    )
    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        create_password_reset_request(
            serializer.validated_data["email"],
            ip_address=get_client_ip(request),
        )
        return Response(
            {
                "detail": "If an active account exists for that email, a password reset instruction has been generated."
            },
            status=status.HTTP_200_OK,
        )


class PasswordResetConfirmView(APIView):
    """Confirm a password reset using a valid reset token."""

    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]
    auth_scope = "RESET"
    authentication_classes = []

    @extend_schema(
        tags=["Authentication"],
        summary="Confirm password reset",
        request=PasswordResetConfirmSerializer,
        responses={200: dict},
    )
    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        confirm_password_reset(
            raw_token=serializer.validated_data["token"],
            new_password=serializer.validated_data["new_password"],
            ip_address=get_client_ip(request),
        )
        return Response({"detail": "Password has been reset successfully."}, status=status.HTTP_200_OK)


class UserListCreateView(APIView):
    """List users or create a new user account (authorized administrators only)."""

    permission_classes = [IsAuthenticated, HasPermission]
    required_permission_map = {
        "GET": "users.view",
        "POST": "users.create",
    }

    @extend_schema(
        tags=["Users"],
        summary="List users",
        responses={200: UserSummarySerializer(many=True)},
    )
    def get(self, request):
        queryset = User.objects.all()
        scope = organization_scope(request.user)
        if scope:
            queryset = queryset.filter(organization_id=scope)
        user_type = request.query_params.get("user_type")
        if user_type:
            queryset = queryset.filter(user_type=user_type)
        is_active = request.query_params.get("is_active")
        if is_active in ("true", "false"):
            queryset = queryset.filter(is_active=(is_active == "true"))

        paginator = StandardResultsSetPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        serializer = UserSummarySerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    @extend_schema(
        tags=["Users"],
        summary="Create user account",
        request=UserCreateSerializer,
        responses={201: UserSummarySerializer},
    )
    def post(self, request):
        serializer = UserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        require_delegation(request.user, serializer.validated_data)
        validate_memberships(request.user, serializer.validated_data)
        user = create_user_account(
            **serializer.validated_data,
            actor=request.user,
            ip_address=get_client_ip(request),
        )
        return Response(UserSummarySerializer(user).data, status=status.HTTP_201_CREATED)


class UserDetailView(APIView):
    """Retrieve or update a user account."""

    permission_classes = [IsAuthenticated, HasPermission]
    required_permission_map = {
        "GET": "users.view",
        "PATCH": "users.update",
        "PUT": "users.update",
    }

    @extend_schema(tags=["Users"], summary="Get user details", responses={200: UserSummarySerializer})
    def get(self, request, user_id: str):
        user = _get_object_by_id(User, user_id)
        require_organization(request.user, user.organization_id)
        return Response(UserSummarySerializer(user).data, status=status.HTTP_200_OK)

    @extend_schema(
        tags=["Users"],
        summary="Update user profile, roles, or branch access",
        request=UserUpdateSerializer,
        responses={200: UserSummarySerializer},
    )
    def patch(self, request, user_id: str):
        user = _get_object_by_id(User, user_id)
        require_organization(request.user, user.organization_id)
        serializer = UserUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        require_delegation(request.user, serializer.validated_data, user)
        validate_memberships(request.user, serializer.validated_data, user)
        updated = update_user_account(
            user,
            validated_data=serializer.validated_data,
            actor=request.user,
            ip_address=get_client_ip(request),
        )
        return Response(UserSummarySerializer(updated).data, status=status.HTTP_200_OK)


class UserStatusView(APIView):
    """Activate or deactivate a user account."""

    permission_classes = [IsAuthenticated, HasPermission]
    required_permission = "users.update"

    @extend_schema(
        tags=["Users"],
        summary="Activate or deactivate a user",
        request=UserStatusSerializer,
        responses={200: UserSummarySerializer},
    )
    def patch(self, request, user_id: str):
        user = _get_object_by_id(User, user_id)
        require_organization(request.user, user.organization_id)
        serializer = UserStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if str(user.id) == str(request.user.id) and not serializer.validated_data["is_active"]:
            return Response(
                {"detail": "You cannot deactivate your own active session account."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        require_delegation(request.user, {}, user)
        updated = set_user_active_status(
            user,
            is_active=serializer.validated_data["is_active"],
            actor=request.user,
            ip_address=get_client_ip(request),
        )
        return Response(UserSummarySerializer(updated).data, status=status.HTTP_200_OK)


class RoleListCreateView(APIView):
    """List RBAC roles or create a custom role."""

    permission_classes = [IsAuthenticated, HasPermission]
    required_permission_map = {
        "GET": "roles.view",
        "POST": "roles.manage",
    }

    @extend_schema(tags=["RBAC"], summary="List RBAC roles", responses={200: RoleSerializer(many=True)})
    def get(self, request):
        roles = Role.objects.all()
        return Response(RoleSerializer(roles, many=True).data, status=status.HTTP_200_OK)

    @extend_schema(
        tags=["RBAC"],
        summary="Create custom RBAC role",
        request=RoleSerializer,
        responses={201: RoleSerializer},
    )
    def post(self, request):
        if organization_scope(request.user):
            raise PermissionDenied("Role definitions are global.")
        serializer = RoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        role = serializer.save(is_system=False)
        record_audit_log(
            action="role.created",
            resource_type="role",
            resource_id=str(role.id),
            actor=request.user,
            ip_address=get_client_ip(request),
            metadata={"code": role.code, "permission_codes": role.permission_codes},
        )
        return Response(RoleSerializer(role).data, status=status.HTTP_201_CREATED)


class RoleDetailView(APIView):
    """Retrieve or update an RBAC role's permissions and status."""

    permission_classes = [IsAuthenticated, HasPermission]
    required_permission_map = {
        "GET": "roles.view",
        "PATCH": "roles.manage",
    }

    @extend_schema(tags=["RBAC"], summary="Get role details", responses={200: RoleSerializer})
    def get(self, request, role_id: str):
        role = _get_object_by_id(Role, role_id)
        return Response(RoleSerializer(role).data, status=status.HTTP_200_OK)

    @extend_schema(
        tags=["RBAC"],
        summary="Update role permissions",
        request=RoleSerializer,
        responses={200: RoleSerializer},
    )
    def patch(self, request, role_id: str):
        role = _get_object_by_id(Role, role_id)
        if organization_scope(request.user):
            raise PermissionDenied("Role definitions are global.")
        if role.is_system or role.code in request.user.role_codes or request.data.get("code", role.code) != role.code:
            raise PermissionDenied()
        serializer = RoleSerializer(role, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        record_audit_log(
            action="role.updated",
            resource_type="role",
            resource_id=str(updated.id),
            actor=request.user,
            ip_address=get_client_ip(request),
            metadata={"code": updated.code, "permission_codes": updated.permission_codes},
        )
        return Response(RoleSerializer(updated).data, status=status.HTTP_200_OK)


class PermissionListView(APIView):
    """List all registered granular permission codes."""

    permission_classes = [IsAuthenticated, HasPermission]
    required_permission = "roles.view"

    @extend_schema(
        tags=["RBAC"],
        summary="List granular permissions",
        responses={200: PermissionSerializer(many=True)},
    )
    def get(self, request):
        permissions = Permission.objects.all()
        return Response(PermissionSerializer(permissions, many=True).data, status=status.HTTP_200_OK)
