from uuid import UUID

import pytest
from django.conf import settings
from django.db import connection
from django.test import Client


def test_settings_are_loaded() -> None:
    assert settings.DEBUG is False
    assert settings.DATABASES["default"]["ENGINE"] == "django.db.backends.postgresql"


@pytest.mark.django_db
def test_database_connection() -> None:
    connection.ensure_connection()
    assert connection.is_usable()


@pytest.mark.django_db
def test_django_serves_health_check(client: Client) -> None:
    response = client.get("/health/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    UUID(response["X-Request-ID"])


def test_rest_framework_defaults() -> None:
    framework = settings.REST_FRAMEWORK
    assert framework["DEFAULT_PERMISSION_CLASSES"] == [
        "rest_framework.permissions.IsAuthenticated"
    ]
    assert framework["DEFAULT_RENDERER_CLASSES"] == [
        "rest_framework.renderers.JSONRenderer"
    ]
    assert framework["DEFAULT_PARSER_CLASSES"] == ["rest_framework.parsers.JSONParser"]
    assert framework["DEFAULT_PAGINATION_CLASS"]
    assert framework["EXCEPTION_HANDLER"]
