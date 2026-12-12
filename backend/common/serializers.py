"""Shared DRF serializer fields compatible with Django MongoDB Backend ObjectIds."""

from __future__ import annotations

from bson import ObjectId
from bson.errors import InvalidId
from django_mongodb_backend.fields import ObjectIdAutoField, ObjectIdField as MongoModelObjectIdField
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers


@extend_schema_field(OpenApiTypes.STR)
class ObjectIdSerializerField(serializers.Field):
    """Serialize MongoDB ObjectId values as 24-char hex strings and validate inputs."""

    def to_representation(self, value: object) -> str | None:
        if value is None:
            return None
        return str(value)

    def to_internal_value(self, data: object) -> ObjectId:
        if isinstance(data, ObjectId):
            return data
        try:
            return ObjectId(str(data))
        except (InvalidId, TypeError) as exc:
            raise serializers.ValidationError("Invalid ObjectId format.") from exc


class MongoModelSerializer(serializers.ModelSerializer):
    """ModelSerializer pre-configured to map MongoDB ObjectId fields cleanly."""

    serializer_field_mapping = {
        **serializers.ModelSerializer.serializer_field_mapping,
        ObjectIdAutoField: ObjectIdSerializerField,
        MongoModelObjectIdField: ObjectIdSerializerField,
    }
