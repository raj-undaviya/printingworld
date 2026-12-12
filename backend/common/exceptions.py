"""Structured API exception formatting for PrintingWorld ERP."""

from __future__ import annotations

from typing import Any

from django.core.exceptions import PermissionDenied, ValidationError as DjangoValidationError
from django.http import Http404
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import exception_handler


def _resolve_error_code(exc: Exception, status_code: int) -> str:
    default_code = getattr(exc, "default_code", None)
    if isinstance(default_code, str) and default_code:
        return default_code
    code_map = {
        400: "bad_request",
        401: "authentication_failed",
        403: "permission_denied",
        404: "not_found",
        405: "method_not_allowed",
        409: "conflict",
        429: "throttled",
    }
    return code_map.get(status_code, "server_error")


def custom_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """Return consistent structured error envelopes across all API endpoints."""
    if isinstance(exc, DjangoValidationError):
        detail = exc.message_dict if hasattr(exc, "message_dict") else {"detail": exc.messages}
        return Response(
            {
                "success": False,
                "error": {
                    "code": "validation_error",
                    "message": "Validation failed.",
                    "details": detail,
                    "status_code": status.HTTP_400_BAD_REQUEST,
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    response = exception_handler(exc, context)
    if response is None:
        return None

    status_code = response.status_code
    code = _resolve_error_code(exc, status_code)

    if isinstance(exc, Http404):
        message = "Resource not found."
    elif isinstance(exc, PermissionDenied):
        message = "You do not have permission to perform this action."
    elif isinstance(exc, APIException):
        if isinstance(response.data, dict) and isinstance(response.data.get("detail"), str):
            message = response.data["detail"]
        elif isinstance(response.data, list) and response.data:
            message = str(response.data[0])
        else:
            message = str(getattr(exc, "default_detail", "Request could not be processed."))
    else:
        message = "Request could not be processed."

    response.data = {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "details": response.data,
            "status_code": status_code,
        },
    }
    return response
