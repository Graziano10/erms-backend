import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from apps.requests_management.enums import RequestStatus, RequestType
from apps.users.models import User
from tests.factories import create_user

pytestmark = pytest.mark.django_db


def _client(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


def test_worker_dashboard_is_complete_and_owner_scoped():
    worker = create_user()
    other = create_user(email="other-dashboard@example.com")
    worker.requests.create(
        request_type=RequestType.LEAVE, status=RequestStatus.PENDING, title="Mine"
    )
    other.requests.create(
        request_type=RequestType.TRAINING, status=RequestStatus.REJECTED, title="Secret"
    )

    response = _client(worker).get("/api/v1/worker/dashboard/")

    assert response.status_code == 200
    data = response.data["data"]
    assert data["summary"] == {
        "total": 1,
        "draft": 0,
        "pending": 1,
        "needs_information": 0,
        "approved": 0,
        "rejected": 0,
        "cancelled": 0,
        "completed": 0,
    }
    assert data["by_type"]["leave"] == 1
    assert data["by_type"]["training"] == 0
    assert [item["title"] for item in data["recent_requests"]] == ["Mine"]
    assert "description" not in data["recent_requests"][0]


def test_manager_worker_dashboard_has_minimal_identity_and_matrix():
    manager = create_user(email="manager-dashboard@example.com", role=User.Role.MANAGER)
    worker = create_user(email="visible-worker@example.com")
    worker.requests.create(
        request_type=RequestType.TRAINING,
        status=RequestStatus.APPROVED,
        title="Training",
    )

    response = _client(manager).get(
        f"/api/v1/manager/workers/{worker.pk}/dashboard/"
    )

    assert response.status_code == 200
    data = response.data["data"]
    assert set(data["worker"]) == {"id", "first_name", "last_name"}
    assert data["summary"]["approved"] == 1
    assert data["by_type_and_status"]["training"]["approved"] == 1


def test_admin_dashboard_global_counts_and_bounded_queries():
    admin = create_user(email="admin-dashboard@example.com", role=User.Role.ADMIN)
    worker = create_user(email="dashboard-worker@example.com")
    worker.requests.create(
        request_type=RequestType.OFFICE_WORK,
        status=RequestStatus.COMPLETED,
        title="Complete",
    )

    with CaptureQueriesContext(connection) as queries:
        response = _client(admin).get("/api/v1/admin/dashboard/")

    assert response.status_code == 200
    assert len(queries) <= 12
    data = response.data["data"]
    assert data["users"]["by_role"]["admin"] == 1
    assert data["requests"]["summary"]["completed"] == 1
    assert data["requests"]["by_type"]["office_work"] == 1
    assert "password" not in str(data).lower()
