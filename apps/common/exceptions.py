import logging
from typing import Any
from uuid import uuid4

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger("api.errors")
ERRORS = {
    400: ("validation_error", "I dati forniti non sono validi."),
    401: ("authentication_failed", "Autenticazione non riuscita."),
    403: ("permission_denied", "Operazione non consentita."),
    404: ("not_found", "Risorsa non trovata."),
    409: ("conflict", "Operazione in conflitto con lo stato corrente."),
    429: ("rate_limit_exceeded", "Troppe richieste. Riprovare più tardi."),
}


def api_exception_handler(exc: Exception, context: dict[str, Any]) -> Response:
    request = context.get("request")
    request_id = getattr(request, "correlation_id", str(uuid4()))
    response = exception_handler(exc, context)
    if response is None:
        logger.exception(
            "internal_error",
            extra={"event": "internal_error", "request_id": request_id},
        )
        response = Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    code, message = ERRORS.get(
        response.status_code, ("internal_error", "Si è verificato un errore interno.")
    )
    details = response.data if response.status_code == 400 else {}
    response.data = {
        "error": {
            "code": code,
            "message": message,
            "details": details,
            "request_id": request_id,
        }
    }
    response["X-Request-ID"] = request_id
    if response.status_code in (401, 403):
        logger.warning(
            "access_denied", extra={"event": "access_denied", "request_id": request_id}
        )
    return response
