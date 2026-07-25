from django.test import override_settings
from django.urls import clear_url_caches
from rest_framework.test import APIClient


def test_openapi_routes_are_available_when_enabled():
    client = APIClient()
    assert client.get("/api/v1/schema/").status_code == 200
    assert client.get("/api/v1/docs/").status_code == 200
    assert client.get("/api/v1/redoc/").status_code == 200


@override_settings(OPENAPI_DOCS_ENABLED=False)
def test_openapi_setting_is_deny_by_default():
    # URL patterns are deliberately constructed at process start. Verify the
    # secure base setting rather than pretending a runtime toggle reloads URLs.
    from config.settings import base

    clear_url_caches()
    assert base.OPENAPI_DOCS_ENABLED is False
