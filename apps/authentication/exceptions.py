from rest_framework.exceptions import APIException
from rest_framework.status import HTTP_401_UNAUTHORIZED


class InvalidCredentials(APIException):
    status_code = HTTP_401_UNAUTHORIZED
    default_detail = "Credenziali non valide o account non disponibile."
    default_code = "authentication_failed"