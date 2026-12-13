"""DRF serializers for authentication, users, roles, and permissions."""

from __future__ import annotations

from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.exceptions import InvalidToken
from rest_framework_simplejwt.serializers import (
    TokenObtainPairSerializer,
    TokenRefreshSerializer,
)
from rest_framework_simplejwt.tokens import RefreshToken

from apps.identity.models import Permission, Role, User
from apps.identity.services import (
    is_token_revoked,
    validate_permission_codes,
    validate_role_codes,
)
from common.serializers import MongoModelSerializer


class UserBranchAccessSerializer(serializers.Serializer):
    branch_id = serializers.CharField(max_length=64)
    branch_code = serializers.CharField(max_length=32, required=False, allow_blank=True, default="")
    access_level = serializers.ChoiceField(
        choices=["manager", "member", "viewer"],
        default="member",
    )
    is_default = serializers.BooleanField(default=False)
    assigned_at = serializers.DateTimeField(read_only=True)


class PermissionSerializer(MongoModelSerializer):
    class Meta:
        model = Permission
        fields = ["id", "code", "name", "module", "description", "is_system", "created_at"]
        read_only_fields = ["id", "is_system", "created_at"]


class RoleSerializer(MongoModelSerializer):
    permission_codes = serializers.ListField(
        child=serializers.CharField(max_length=100),
        default=list,
    )

    class Meta:
        model = Role
        fields = [
            "id",
            "code",
            "name",
            "description",
            "permission_codes",
            "is_system",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "is_system", "created_at", "updated_at"]

    def validate_permission_codes(self, value: list[str]) -> list[str]:
        return validate_permission_codes(value)


class UserSummarySerializer(MongoModelSerializer):
    role_codes = serializers.ListField(child=serializers.CharField(), read_only=True)
    direct_permissions = serializers.ListField(child=serializers.CharField(), read_only=True)
    effective_permissions = serializers.SerializerMethodField()
    branch_access = UserBranchAccessSerializer(many=True, read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "public_id",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "phone",
            "user_type",
            "organization_id",
            "default_branch_id",
            "role_codes",
            "direct_permissions",
            "effective_permissions",
            "branch_access",
            "is_active",
            "is_staff",
            "last_login",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_effective_permissions(self, obj: User) -> list[str]:
        return sorted(obj.get_effective_permissions())


class UserCreateSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=10)
    first_name = serializers.CharField(max_length=80, required=False, allow_blank=True, default="")
    last_name = serializers.CharField(max_length=80, required=False, allow_blank=True, default="")
    phone = serializers.CharField(max_length=32, required=False, allow_blank=True, default="")
    user_type = serializers.ChoiceField(
        choices=User.USER_TYPE_CHOICES,
        default=User.USER_TYPE_STAFF,
    )
    organization_id = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")
    default_branch_id = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")
    role_codes = serializers.ListField(
        child=serializers.CharField(max_length=64),
        required=False,
        default=list,
    )
    direct_permissions = serializers.ListField(
        child=serializers.CharField(max_length=100),
        required=False,
        default=list,
    )
    branch_access = UserBranchAccessSerializer(many=True, required=False, default=list)
    is_active = serializers.BooleanField(default=True)

    def validate_email(self, value: str) -> str:
        normalized = value.strip().lower()
        if User.objects.filter(email=normalized).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return normalized

    def validate_password(self, value: str) -> str:
        validate_password(value)
        return value

    def validate_role_codes(self, value: list[str]) -> list[str]:
        return validate_role_codes(value)

    def validate_direct_permissions(self, value: list[str]) -> list[str]:
        return validate_permission_codes(value)


class UserUpdateSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=80, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=80, required=False, allow_blank=True)
    phone = serializers.CharField(max_length=32, required=False, allow_blank=True)
    user_type = serializers.ChoiceField(choices=User.USER_TYPE_CHOICES, required=False)
    organization_id = serializers.CharField(max_length=64, required=False, allow_blank=True)
    default_branch_id = serializers.CharField(max_length=64, required=False, allow_blank=True)
    role_codes = serializers.ListField(
        child=serializers.CharField(max_length=64),
        required=False,
    )
    direct_permissions = serializers.ListField(
        child=serializers.CharField(max_length=100),
        required=False,
    )
    branch_access = UserBranchAccessSerializer(many=True, required=False)
    is_active = serializers.BooleanField(required=False)


class UserStatusSerializer(serializers.Serializer):
    is_active = serializers.BooleanField()


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Issues JWT tokens with stringified ObjectId user_id and user profile metadata."""

    @classmethod
    def get_token(cls, user: User):
        token = super().get_token(user)
        token["user_id"] = str(user.id)
        token["public_id"] = str(user.public_id)
        token["email"] = user.email
        token["user_type"] = user.user_type
        token["roles"] = list(user.role_codes or [])
        return token

    def validate(self, attrs):
        if "email" in attrs and isinstance(attrs["email"], str):
            attrs["email"] = attrs["email"].strip().lower()
        data = super().validate(attrs)
        data["user"] = UserSummarySerializer(self.user).data
        return data


class MongoTokenRefreshSerializer(TokenRefreshSerializer):
    """Enforces MongoDB RevokedToken blacklist check during refresh token rotation."""

    def validate(self, attrs):
        refresh = RefreshToken(attrs["refresh"])
        jti = str(refresh.get("jti", ""))
        if is_token_revoked(jti):
            raise InvalidToken("Refresh token has been revoked.")

        data = super().validate(attrs)
        # If ROTATE_REFRESH_TOKENS is enabled, revoke the previous refresh jti
        if "refresh" in data and jti:
            from datetime import datetime, timezone as dt_timezone
            from apps.identity.models import RevokedToken

            exp_ts = refresh.get("exp")
            expires_at = (
                datetime.fromtimestamp(exp_ts, tz=dt_timezone.utc)
                if exp_ts
                else None
            )
            if expires_at:
                _, created = RevokedToken.objects.get_or_create(
                    jti=jti,
                    defaults={
                        "user_id": str(refresh.get("user_id", "")),
                        "token_type": "refresh",
                        "expires_at": expires_at,
                    },
                )
                if not created:
                    raise InvalidToken("Refresh token has been revoked.")
        return data


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, min_length=10)

    def validate_new_password(self, value: str) -> str:
        validate_password(value)
        return value
