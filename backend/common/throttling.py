"""Bounded authentication counters without raw IP, email or token cache keys."""

import time

from django.conf import settings
from django.core.cache import caches
from django.utils.crypto import salted_hmac
from redis.exceptions import RedisError
from rest_framework.exceptions import APIException
from rest_framework.throttling import BaseThrottle

from common.audit import get_client_ip


class LimitUnavailable(APIException):
    status_code = 503
    default_detail = "Authentication temporarily unavailable."


class AuthThrottle(BaseThrottle):
    def allow_request(self, request, view):
        scope = view.auth_scope
        ip_limit, subject_limit = settings.AUTH_LIMITS[scope]
        seconds = settings.AUTH_WINDOW_SECONDS
        window, elapsed = divmod(int(time.time()), seconds)
        self.remaining = seconds - elapsed
        cache = caches["auth_limits" if "auth_limits" in settings.CACHES else "default"]

        def allowed(kind, value, limit):
            digest = salted_hmac("auth-limit", value, algorithm="sha256").hexdigest()
            key = f"pw:{scope}:{window}:{kind}:{digest}"
            try:
                if cache.add(key, 1, timeout=seconds + 1):
                    return True
                return cache.incr(key) <= limit
            except (RedisError, OSError, ValueError):
                raise LimitUnavailable() from None

        if not allowed("ip", get_client_ip(request), ip_limit):
            return False
        field = {"REFRESH": "refresh", "RESET": "token"}.get(scope, "email")
        if not hasattr(request.data, "get"):
            return True
        value = request.data.get(field)
        if not isinstance(value, str) or not value.strip():
            return True
        subject = value.strip().casefold() if field == "email" else value.strip()
        return allowed("subject", subject, subject_limit)

    def wait(self):
        return self.remaining
