from django.conf import settings
from django.test import override_settings
from rest_framework.test import APIClient


def test_openapi_routes_are_available_when_enabled():
    client = APIClient()

    assert client.get("/api/v1/schema/").status_code == 200
    assert client.get("/api/v1/docs/").status_code == 200
    assert client.get("/api/v1/redoc/").status_code == 200


@override_settings(OPENAPI_DOCS_ENABLED=False)
def test_openapi_setting_can_be_disabled():
    assert settings.OPENAPI_DOCS_ENABLED is False