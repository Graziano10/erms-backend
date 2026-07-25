import uuid

import pytest
from rest_framework.test import APIClient

from apps.users.models import User
from tests.factories import create_user

pytestmark = pytest.mark.django_db

ROLE_ENDPOINTS = {
    User.Role.WORKER: (
        ("get", "/api/v1/worker/dashboard/"),
        ("get", "/api/v1/worker/requests/"),
        ("post", "/api/v1/worker/requests/"),
        ("get", "/api/v1/worker/requests/{id}/"),
        ("patch", "/api/v1/worker/requests/{id}/"),
        ("post", "/api/v1/worker/requests/{id}/submit/"),
        ("post", "/api/v1/worker/requests/{id}/cancel/"),
        ("post", "/api/v1/worker/requests/{id}/provide-information/"),
    ),
    User.Role.MANAGER: (
        ("get", "/api/v1/manager/dashboard/"),
        ("get", "/api/v1/manager/requests/"),
        ("get", "/api/v1/manager/requests/{id}/"),
        ("get", "/api/v1/manager/workers/"),
        ("get", "/api/v1/manager/workers/{id}/dashboard/"),
        ("post", "/api/v1/manager/requests/{id}/approve/"),
        ("post", "/api/v1/manager/requests/{id}/reject/"),
        ("post", "/api/v1/manager/requests/{id}/request-information/"),
        ("post", "/api/v1/manager/requests/{id}/complete/"),
    ),
    User.Role.ADMIN: (
        ("get", "/api/v1/admin/dashboard/"),
        ("get", "/api/v1/admin/requests/"),
        ("get", "/api/v1/admin/requests/{id}/"),
        ("get", "/api/v1/admin/users/"),
        ("get", "/api/v1/admin/users/{id}/dashboard/"),
        ("get", "/api/v1/admin/audit-logs/"),
    ),
}


@pytest.mark.parametrize("namespace_role,endpoints", ROLE_ENDPOINTS.items())
@pytest.mark.parametrize("actor_role", list(User.Role.values))
def test_role_endpoint_isolation_matrix(namespace_role, endpoints, actor_role):
    """Every operational route denies both authenticated cross-role callers."""
    actor = create_user(
        email=f"{namespace_role.lower()}-{actor_role.lower()}@example.com",
        role=actor_role,
    )
    client = APIClient()
    client.force_authenticate(actor)
    identifier = uuid.uuid4()
    for method, template in endpoints:
        response = getattr(client, method)(
            template.format(id=identifier), {}, format="json"
        )
        if actor_role == namespace_role:
            assert response.status_code != 403
        else:
            assert response.status_code == 403


def test_worker_cannot_read_another_workers_request():
    owner = create_user(email="owner@example.com")
    intruder = create_user(email="intruder@example.com")
    request = owner.requests.create(request_type="LEAVE", title="Private")
    client = APIClient()
    client.force_authenticate(intruder)
    response = client.get(f"/api/v1/worker/requests/{request.pk}/")
    assert response.status_code == 404
