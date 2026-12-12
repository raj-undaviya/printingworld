"""MongoDB document models for Organization profiles and Branch facilities."""

from __future__ import annotations

from django.db import models
from django_mongodb_backend.fields import EmbeddedModelField
from django_mongodb_backend.models import EmbeddedModel

from common.models import AuditMetadata, TimeStampedModel


class Address(EmbeddedModel):
    """Embedded postal address document."""

    line1 = models.CharField(max_length=200, blank=True, default="")
    line2 = models.CharField(max_length=200, blank=True, default="")
    city = models.CharField(max_length=100, blank=True, default="")
    state = models.CharField(max_length=100, blank=True, default="")
    postal_code = models.CharField(max_length=20, blank=True, default="")
    country = models.CharField(max_length=64, default="India")


class TaxRegistration(EmbeddedModel):
    """Embedded tax & Indian GST compliance metadata."""

    gstin = models.CharField(max_length=20, blank=True, default="")
    pan = models.CharField(max_length=16, blank=True, default="")
    legal_name = models.CharField(max_length=200, blank=True, default="")
    state_code = models.CharField(max_length=8, blank=True, default="")


class BranchCapabilities(EmbeddedModel):
    """Embedded capability flags preparing branches for multi-printer and warehouse modules."""

    has_print_farm = models.BooleanField(default=True)
    has_warehouse = models.BooleanField(default=True)
    has_retail_counter = models.BooleanField(default=False)
    supports_dispatch = models.BooleanField(default=True)


class Organization(TimeStampedModel):
    """Primary tenant / company organization document."""

    code = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=200)
    legal_name = models.CharField(max_length=200, blank=True, default="")
    email = models.EmailField(blank=True, default="")
    phone = models.CharField(max_length=32, blank=True, default="")
    website = models.URLField(blank=True, default="")
    base_currency = models.CharField(max_length=3, default="INR")
    timezone = models.CharField(max_length=64, default="Asia/Kolkata")

    address = EmbeddedModelField(embedded_model=Address, null=True, blank=True)
    tax_registration = EmbeddedModelField(embedded_model=TaxRegistration, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    audit = EmbeddedModelField(embedded_model=AuditMetadata, null=True, blank=True)

    class Meta:
        db_table = "organizations"
        ordering = ["name"]
        indexes = [
            models.Index(fields=["code"], name="org_code_idx"),
            models.Index(fields=["is_active"], name="org_active_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"


class Branch(TimeStampedModel):
    """Branch / facility document supporting multi-branch and multi-warehouse growth."""

    TYPE_HQ = "hq"
    TYPE_FACTORY = "factory"
    TYPE_WAREHOUSE = "warehouse"
    TYPE_RETAIL = "retail"
    TYPE_HYBRID = "hybrid"
    TYPE_CHOICES = [
        (TYPE_HQ, "Headquarters"),
        (TYPE_FACTORY, "Print Farm / Factory"),
        (TYPE_WAREHOUSE, "Warehouse"),
        (TYPE_RETAIL, "Retail & Pickup"),
        (TYPE_HYBRID, "Hybrid Facility"),
    ]

    STATUS_ACTIVE = "active"
    STATUS_INACTIVE = "inactive"
    STATUS_MAINTENANCE = "maintenance"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_INACTIVE, "Inactive"),
        (STATUS_MAINTENANCE, "Maintenance"),
    ]

    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="branches",
    )
    code = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=200)
    branch_type = models.CharField(max_length=32, choices=TYPE_CHOICES, default=TYPE_HYBRID)
    status = models.CharField(max_length=32, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    email = models.EmailField(blank=True, default="")
    phone = models.CharField(max_length=32, blank=True, default="")

    address = EmbeddedModelField(embedded_model=Address, null=True, blank=True)
    capabilities = EmbeddedModelField(embedded_model=BranchCapabilities, null=True, blank=True)
    is_default = models.BooleanField(default=False)
    audit = EmbeddedModelField(embedded_model=AuditMetadata, null=True, blank=True)

    class Meta:
        db_table = "branches"
        ordering = ["code"]
        indexes = [
            models.Index(fields=["code"], name="branch_code_idx"),
            models.Index(fields=["organization", "status"], name="branch_org_status_idx"),
            models.Index(fields=["branch_type"], name="branch_type_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"
