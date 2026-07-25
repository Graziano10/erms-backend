import logging
import time
from collections.abc import Callable
from uuid import UUID, uuid4

from django.http import HttpRequest, HttpResponse

from apps.audit.context import audit_request_context

logger = logging.getLogger("http.request")


class CorrelationIdMiddleware:
    header_name = "X-Request-ID"

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        request_id = self._request_id(request.headers.get(self.header_name))
        request.correlation_id = request_id  # type: ignore[attr-defined]
        token = audit_request_context.set(
            {
                "request_id": request_id,
                "ip_address": request.META.get("REMOTE_ADDR", ""),
                "user_agent": request.META.get("HTTP_USER_AGENT", ""),
            }
        )
        started = time.monotonic()
        try:
            response = self.get_response(request)
            response[self.header_name] = request_id
            duration = round((time.monotonic() - started) * 1000, 2)
            user = getattr(request, "user", None)
            logger.info(
                "http_request",
                extra={
                    "event": "slow_request" if duration >= 1000 else "http_request",
                    "request_id": request_id,
                    "path": request.path,
                    "method": request.method,
                    "status_code": response.status_code,
                    "duration_ms": duration,
                    "user_id": str(user.pk)
                    if getattr(user, "is_authenticated", False)
                    else None,
                    "role": getattr(user, "role", None),
                },
            )
            return response
        finally:
            audit_request_context.reset(token)

    @staticmethod
    def _request_id(value: str | None) -> str:
        if value:
            try:
                return str(UUID(value))
            except ValueError:
                pass
        return str(uuid4())
