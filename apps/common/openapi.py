def api_v1_endpoints_only(endpoints):
    """Exclude aliases outside the versioned API from the published contract."""
    return [endpoint for endpoint in endpoints if endpoint[0].startswith("/api/v1/")]


def add_standard_error_contracts(result, generator, request, public):
    """Attach the stable exception-handler envelope to applicable operations."""
    error_response = {
        "content": {
            "application/json": {
                "schema": {"$ref": "#/components/schemas/ErrorResponse"}
            }
        },
        "description": "Standard API error envelope.",
    }
    for path, path_item in result["paths"].items():
        for method in ("get", "post", "put", "patch", "delete"):
            operation = path_item.get(method)
            if not operation:
                continue
            responses = operation["responses"]
            protected = bool(operation.get("security"))
            if protected:
                for code in ("401", "403", "429"):
                    responses.setdefault(code, error_response)
            if method in {"post", "put", "patch"}:
                responses.setdefault("400", error_response)
            if "{" in path:
                responses.setdefault("404", error_response)
            transition_prefixes = (
                "/api/v1/manager/requests/",
                "/api/v1/worker/requests/",
            )
            if path.startswith(transition_prefixes):
                if method in {"post", "patch"} and "{" in path:
                    responses.setdefault("409", error_response)
    return result
