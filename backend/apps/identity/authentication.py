"""JWT authentication integrated with MongoDB ObjectIds and token revocation."""

from __future__ import annotations

from bson import ObjectId
from bson.errors import InvalidId
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed, InvalidToken

from apps.identity.models import RevokedToken


class MongoJWTAuthenticationScheme(OpenApiAuthenticationExtension):
    """OpenAPI schema definition for MongoJWTAuthentication."""

    target_class = "apps.identity.authentication.MongoJWTAuthentication"
    name = "bearerAuth"

    def get_security_definition(self, auto_schema):
        return {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
        }


class MongoJWTAuthentication(JWTAuthentication):
    """Validates JWT tokens against MongoDB ObjectId user IDs and RevokedToken store."""

    def get_validated_token(self, raw_token: bytes):
        token = super().get_validated_token(raw_token)
        jti = token.get("jti")
        if jti and RevokedToken.objects.filter(jti=str(jti)).exists():
            raise InvalidToken("Token has been revoked.")
        return token

    def get_user(self, validated_token):
        user_id = validated_token.get("user_id")
        if not user_id:
            raise InvalidToken("Token contained no recognizable user identification.")

        try:
            lookup_id = ObjectId(str(user_id))
        except (InvalidId, TypeError) as exc:
            raise InvalidToken("Token contained an invalid user identifier.") from exc

        try:
            user = self.user_model.objects.get(id=lookup_id)
        except self.user_model.DoesNotExist as exc:
            raise AuthenticationFailed("User not found.", code="user_not_found") from exc

        if not user.is_active:
            raise AuthenticationFailed("User account is inactive.", code="user_inactive")

        return user
