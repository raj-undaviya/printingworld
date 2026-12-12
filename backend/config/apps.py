from django.contrib.admin.apps import AdminConfig
from django.contrib.auth.apps import AuthConfig
from django.contrib.contenttypes.apps import ContentTypesConfig


class MongoAdminConfig(AdminConfig):
    """Ensure Django admin models use MongoDB ObjectId primary keys."""

    default_auto_field = "django_mongodb_backend.fields.ObjectIdAutoField"


class MongoAuthConfig(AuthConfig):
    """Ensure Django auth models use MongoDB ObjectId primary keys."""

    default_auto_field = "django_mongodb_backend.fields.ObjectIdAutoField"


class MongoContentTypesConfig(ContentTypesConfig):
    """Ensure Django contenttypes models use MongoDB ObjectId primary keys."""

    default_auto_field = "django_mongodb_backend.fields.ObjectIdAutoField"
