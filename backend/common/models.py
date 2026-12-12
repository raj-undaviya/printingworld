"""Common abstract models, embedded metadata, and persistent audit log model."""

from django.db import models
from django_mongodb_backend.fields import ObjectIdAutoField
from django_mongodb_backend.models import EmbeddedModel


class TimeStampedModel(models.Model):
    """Abstract base model with ObjectId primary key and UTC timestamps."""

    id = ObjectIdAutoField(primary_key=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class AuditMetadata(EmbeddedModel):
    """Bounded embedded audit metadata stored inside business documents."""

    created_by_id = models.CharField(max_length=64, blank=True, default="")
    created_by_email = models.EmailField(blank=True, default="")
    updated_by_id = models.CharField(max_length=64, blank=True, default="")
    updated_by_email = models.EmailField(blank=True, default="")
    source = models.CharField(max_length=64, blank=True, default="api")
    notes = models.CharField(max_length=500, blank=True, default="")


class AuditLog(models.Model):
    """Immutable audit log document for critical identity, RBAC, and business actions."""

    id = ObjectIdAutoField(primary_key=True)
    actor_id = models.CharField(max_length=64, blank=True, default="")
    actor_email = models.EmailField(blank=True, default="")
    action = models.CharField(max_length=120)
    resource_type = models.CharField(max_length=120)
    resource_id = models.CharField(max_length=64, blank=True, default="")
    organization_id = models.CharField(max_length=64, blank=True, default="")
    branch_id = models.CharField(max_length=64, blank=True, default="")
    status = models.CharField(max_length=32, default="success")
    ip_address = models.CharField(max_length=64, blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "audit_logs"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["resource_type", "resource_id"], name="audit_resource_idx"),
            models.Index(fields=["actor_id", "-created_at"], name="audit_actor_created_idx"),
            models.Index(fields=["action", "-created_at"], name="audit_action_created_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.action} on {self.resource_type}:{self.resource_id}"
