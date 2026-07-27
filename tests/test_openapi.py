from django.conf import settings
from django.test import override_settings
from drf_spectacular.generators import SchemaGenerator
from rest_framework.test import APIClient


def test_openapi_routes_are_available_when_enabled():
    client = APIClient()

    assert client.get("/api/v1/schema/").status_code == 200
    assert client.get("/api/v1/docs/").status_code == 200
    assert client.get("/api/v1/redoc/").status_code == 200


@override_settings(OPENAPI_DOCS_ENABLED=False)
def test_openapi_setting_can_be_disabled():
    assert settings.OPENAPI_DOCS_ENABLED is False


def test_authentication_openapi_contract():
    schema = SchemaGenerator().get_schema(request=None, public=True)
    paths = schema["paths"]
    auth_operations = {
        "/api/v1/auth/register/": ("post", "201", False),
        "/api/v1/auth/login/": ("post", "200", False),
        "/api/v1/auth/refresh/": ("post", "200", False),
        "/api/v1/auth/logout/": ("post", "204", True),
        "/api/v1/auth/change-password/": ("post", "204", True),
        "/api/v1/auth/me/": ("get", "200", True),
    }

    assert schema["components"]["securitySchemes"]["jwtAuth"] == {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT",
    }

    for path, (method, success_status, protected) in auth_operations.items():
        operation = paths[path][method]
        assert operation["operationId"]
        assert success_status in operation["responses"]
        assert operation.get("security", []) == ([{"jwtAuth": []}] if protected else [])

    for path in auth_operations:
        method = auth_operations[path][0]
        operation = paths[path][method]
        if path != "/api/v1/auth/me/":
            assert operation["requestBody"]["required"] is True
            assert "application/json" in operation["requestBody"]["content"]

    components = schema["components"]["schemas"]
    login_data = components["LoginData"]["properties"]
    assert set(login_data) == {"access", "refresh", "user"}
    assert set(components["RefreshData"]["properties"]) == {"access", "refresh"}
    assert paths["/api/v1/auth/me/"]["get"]["responses"]["200"]["content"][
        "application/json"
    ]["schema"] == {"$ref": "#/components/schemas/UserResponse"}

    response_schema_names = {
        "UserResponse",
        "User",
        "LoginResponse",
        "LoginData",
        "LoginUser",
        "RefreshResponse",
        "RefreshData",
    }
    for name in response_schema_names:
        assert "password" not in components[name].get("properties", {})

    assert components["LoginRequest"]["properties"]["password"]["writeOnly"] is True
    registration = components["RegistrationRequest"]["properties"]
    assert registration["password"]["writeOnly"] is True
    assert registration["password_confirmation"]["writeOnly"] is True
    change_password = components["ChangePasswordRequest"]["properties"]
    assert change_password["current_password"]["writeOnly"] is True
    assert change_password["new_password"]["writeOnly"] is True

    def assert_refs_resolve(value):
        if isinstance(value, dict):
            reference = value.get("$ref")
            if reference:
                assert reference.startswith("#/components/schemas/")
                assert reference.rsplit("/", 1)[-1] in components
            for child in value.values():
                assert_refs_resolve(child)
        elif isinstance(value, list):
            for child in value:
                assert_refs_resolve(child)

    assert_refs_resolve(schema)
