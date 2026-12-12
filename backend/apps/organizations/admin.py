from django.contrib import admin

from apps.organizations.models import Branch, Organization


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "base_currency", "is_active", "created_at")
    search_fields = ("code", "name")


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "organization", "branch_type", "status", "is_default")
    search_fields = ("code", "name")
    list_filter = ("branch_type", "status")
