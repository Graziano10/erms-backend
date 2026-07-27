from django.conf import settings
from django.test import override_settings
from drf_spectacular.generators import SchemaGenerator
from rest_framework.test import APIClient

HTTP_METHODS = {"get", "post", "put", "patch", "delete"}
PUBLIC_PATHS = {
    "/api/v1/auth/register/",
    "/api/v1/auth/login/",
    "/api/v1/auth/refresh/",
    "/api/v1/health/",
    "/api/v1/health/ready/",
}
EMPTY_REQUEST_OPERATIONS = {
    # These account transitions validate an empty object and accept no fields.
    ("/api/v1/admin/users/{id}/activate/", "post"),
    ("/api/v1/admin/users/{id}/approve/", "post"),
    ("/api/v1/admin/users/{id}/suspend/", "post"),
}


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


def test_complete_openapi_contract_matches_wired_api_and_has_no_structural_gaps():
    generator = SchemaGenerator()
    schema = generator.get_schema(request=None, public=True)
    operations = {
        (path, method): value
        for path, path_item in schema["paths"].items()
        for method, value in path_item.items()
        if method in HTTP_METHODS
    }
    wired = {
        (path.replace("{pk}", "{id}"), method.lower())
        for path, _regex, method, _callback in generator._get_paths_and_endpoints()
        if path.startswith("/api/v1/")
        and path not in {"/api/v1/schema/", "/api/v1/docs/", "/api/v1/redoc/"}
    }
    assert set(operations) == wired

    operation_ids = [operation["operationId"] for operation in operations.values()]
    assert len(operation_ids) == len(set(operation_ids))

    body_capable_operations = {
        key for key in operations if key[1] in {"post", "put", "patch"}
    }
    operations_without_request_bodies = {
        key
        for key in body_capable_operations
        if "requestBody" not in operations[key]
    }
    assert operations_without_request_bodies == EMPTY_REQUEST_OPERATIONS

    for (path, method), operation in operations.items():
        assert operation.get("security", []) == (
            [] if path in PUBLIC_PATHS else [{"jwtAuth": []}]
        )
        if method in {"post", "put", "patch"} and (path, method) not in (
            EMPTY_REQUEST_OPERATIONS
        ):
            body = operation["requestBody"]
            assert set(body["content"]) == {"application/json"}
        for name in [part[1:-1] for part in path.split("/") if part.startswith("{")]:
            parameters = operation.get("parameters", [])
            assert any(
                parameter["name"] == name
                and parameter["in"] == "path"
                and parameter["required"] is True
                for parameter in parameters
            )
        for code, response in operation["responses"].items():
            if code.startswith("2") and code != "204":
                assert response.get("description") != "No response body"
                media = response["content"]["application/json"]
                assert media.get("schema")

    components = schema["components"]["schemas"]

    def assert_refs_resolve(value):
        if isinstance(value, dict):
            if reference := value.get("$ref"):
                assert reference.startswith("#/components/schemas/")
                assert reference.rsplit("/", 1)[-1] in components
            for child in value.values():
                assert_refs_resolve(child)
        elif isinstance(value, list):
            for child in value:
                assert_refs_resolve(child)

    assert_refs_resolve(schema)


def test_lists_filters_actions_health_and_sensitive_fields_are_explicit():
    schema = SchemaGenerator().get_schema(request=None, public=True)
    paths = schema["paths"]
    filter_names = {
        "status",
        "request_type",
        "requester",
        "created_from",
        "created_to",
        "requested_from",
        "requested_to",
        "search",
        "ordering",
        "page",
        "page_size",
    }
    for prefix in ("admin", "manager", "worker"):
        operation = paths[f"/api/v1/{prefix}/requests/"]["get"]
        assert {item["name"] for item in operation["parameters"]} == filter_names
        response = operation["responses"]["200"]["content"]["application/json"]
        assert response["schema"]["$ref"].startswith("#/components/schemas/Paginated")

    action_requests = {
        "/api/v1/manager/requests/{id}/approve/": "ReviewActionRequest",
        "/api/v1/manager/requests/{id}/complete/": "ReviewActionRequest",
        "/api/v1/manager/requests/{id}/reject/": "ReviewActionRequest",
        "/api/v1/manager/requests/{id}/request-information/": "ReviewActionRequest",
        "/api/v1/worker/requests/{id}/cancel/": "RequestActionRequest",
        "/api/v1/worker/requests/{id}/provide-information/": (
            "ProvideInformationRequest"
        ),
        "/api/v1/worker/requests/{id}/submit/": "RequestActionRequest",
    }
    for path, component in action_requests.items():
        operation = paths[path]["post"]
        request_schema = operation["requestBody"]["content"]["application/json"][
            "schema"
        ]
        assert request_schema == {"$ref": f"#/components/schemas/{component}"}
        success_schema = operation["responses"]["200"]["content"]["application/json"][
            "schema"
        ]
        assert success_schema == {"$ref": "#/components/schemas/RequestResponse"}
        assert "409" in operation["responses"]

    for path in ("/api/v1/health/", "/api/v1/health/ready/"):
        operation = paths[path]["get"]
        assert operation.get("security", []) == []
        assert operation["responses"]["200"]["content"]["application/json"][
            "schema"
        ] == {"$ref": "#/components/schemas/StatusResponse"}

    response_component_names = {
        reference.rsplit("/", 1)[-1]
        for path_item in paths.values()
        for operation in path_item.values()
        if isinstance(operation, dict) and "responses" in operation
        for response in operation["responses"].values()
        for media in response.get("content", {}).values()
        if (reference := media.get("schema", {}).get("$ref"))
    }
    for name in response_component_names:
        assert not {"password", "secret", "token"} & set(
            schema["components"]["schemas"][name].get("properties", {})
        )
