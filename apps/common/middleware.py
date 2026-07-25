from collections.abc import Callable
from uuid import UUID, uuid4

from django.http import HttpRequest, HttpResponse


class CorrelationIdMiddleware:
    header_name = "X-Request-ID"

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        request_id = self._request_id(request.headers.get(self.header_name))
        request.correlation_id = request_id  # type: ignore[attr-defined]
        response = self.get_response(request)
        response[self.header_name] = request_id
        return response

    @staticmethod
    def _request_id(value: str | None) -> str:
        if value:
            try:
                return str(UUID(value))
            except ValueError:
                pass
        return str(uuid4())
