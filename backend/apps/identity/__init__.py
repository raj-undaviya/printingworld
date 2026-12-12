from django.apps import AppConfig


class IdentityConfig(AppConfig):
    default_auto_field = "django_mongodb_backend.fields.ObjectIdAutoField"
    name = "apps.identity"
    verbose_name = "Identity & Access Control"
