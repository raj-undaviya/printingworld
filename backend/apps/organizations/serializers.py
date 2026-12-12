"""DRF serializers for Organization and Branch models."""

from __future__ import annotations

from rest_framework import serializers

from apps.organizations.models import Branch, Organization
from common.serializers import MongoModelSerializer, ObjectIdSerializerField


class AddressSerializer(serializers.Serializer):
    line1 = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    line2 = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    city = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    state = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    postal_code = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")
    country = serializers.CharField(max_length=64, required=False, default="India")


class TaxRegistrationSerializer(serializers.Serializer):
    gstin = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")
    pan = serializers.CharField(max_length=16, required=False, allow_blank=True, default="")
    legal_name = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    state_code = serializers.CharField(max_length=8, required=False, allow_blank=True, default="")


class BranchCapabilitiesSerializer(serializers.Serializer):
    has_print_farm = serializers.BooleanField(default=True)
    has_warehouse = serializers.BooleanField(default=True)
    has_retail_counter = serializers.BooleanField(default=False)
    supports_dispatch = serializers.BooleanField(default=True)


class AuditMetadataSerializer(serializers.Serializer):
    created_by_id = serializers.CharField(read_only=True)
    created_by_email = serializers.EmailField(read_only=True)
    updated_by_id = serializers.CharField(read_only=True)
    updated_by_email = serializers.EmailField(read_only=True)
    source = serializers.CharField(read_only=True)
    notes = serializers.CharField(read_only=True)


class OrganizationSerializer(MongoModelSerializer):
    address = AddressSerializer(required=False)
    tax_registration = TaxRegistrationSerializer(required=False)
    audit = AuditMetadataSerializer(read_only=True)

    class Meta:
        model = Organization
        fields = [
            "id",
            "code",
            "name",
            "legal_name",
            "email",
            "phone",
            "website",
            "base_currency",
            "timezone",
            "address",
            "tax_registration",
            "is_active",
            "audit",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "audit", "created_at", "updated_at"]


class BranchSerializer(MongoModelSerializer):
    organization_id = ObjectIdSerializerField()
    address = AddressSerializer(required=False)
    capabilities = BranchCapabilitiesSerializer(required=False)
    audit = AuditMetadataSerializer(read_only=True)

    class Meta:
        model = Branch
        fields = [
            "id",
            "organization_id",
            "code",
            "name",
            "branch_type",
            "status",
            "email",
            "phone",
            "address",
            "capabilities",
            "is_default",
            "audit",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "audit", "created_at", "updated_at"]


class BranchMemberAssignSerializer(serializers.Serializer):
    user_id = serializers.CharField()
    access_level = serializers.ChoiceField(
        choices=["manager", "member", "viewer"],
        default="member",
    )
    is_default = serializers.BooleanField(default=False)
