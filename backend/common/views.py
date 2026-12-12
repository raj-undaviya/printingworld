"""Health and infrastructure readiness endpoints."""

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from common.mongodb import verify_mongodb_connection


class HealthCheckView(APIView):
    """Verify API availability and MongoDB Atlas connectivity."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=["System"],
        summary="Service & MongoDB health check",
        responses={200: dict, 503: dict},
    )
    def get(self, request):
        mongo = verify_mongodb_connection()
        http_status = (
            status.HTTP_200_OK if mongo.connected else status.HTTP_503_SERVICE_UNAVAILABLE
        )
        return Response(
            {
                "status": "ok" if mongo.connected else "degraded",
                "api_version": "v1",
                "database": mongo.to_dict(),
            },
            status=http_status,
        )
