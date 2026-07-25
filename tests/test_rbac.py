import uuid

import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.audit.models import AuditEvent
from apps.users.models import User
from tests.factories import create_user


def authenticated_client(user):
    client = APIClient()
    client.credentials(
        HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}"
    )
    return client


@pytest.mark.django_db
def test_role_namespace_matrix_and_anonymous_access():
    worker = create_user()
    manager = create_user(email="manager@example.com", role=User.Role.MANAGER)
    admin = create_user(email="admin@example.com", role=User.Role.ADMIN, is_staff=True)

    assert APIClient().get("/api/v1/worker/me/").status_code == 401
    assert authenticated_client(worker).get("/api/v1/worker/me/").status_code == 200
    assert authenticated_client(manager).get("/api/v1/worker/me/").status_code == 403
    assert authenticated_client(admin).get("/api/v1/worker/me/").status_code == 403
    assert authenticated_client(worker).get("/api/v1/manager/me/").status_code == 403
    assert authenticated_client(manager).get("/api/v1/manager/me/").status_code == 200
    assert authenticated_client(admin).get("/api/v1/manager/me/").status_code == 403
    assert authenticated_client(worker).get("/api/v1/admin/users/").status_code == 403
    assert authenticated_client(manager).get("/api/v1/admin/users/").status_code == 403
    assert authenticated_client(admin).get("/api/v1/admin/users/").status_code == 200


@pytest.mark.django_db
def test_admin_actions_are_validated_and_audited():
    admin = create_user(email="admin@example.com", role=User.Role.ADMIN, is_staff=True)
    pending = create_user(
        email="pending@example.com", status=User.Status.PENDING, is_active=False
    )
    client = authenticated_client(admin)

    approve = client.post(
        f"/api/v1/admin/users/{pending.pk}/approve/", {}, format="json"
    )
    assert approve.status_code == 200
    pending.refresh_from_db()
    assert (pending.status, pending.is_active) == (User.Status.ACTIVE, True)
    assert AuditEvent.objects.filter(
        actor=admin, action__startswith="USER_ACTIVE:"
    ).exists()

    changed = client.post(
        f"/api/v1/admin/users/{pending.pk}/change-role/",
        {"role": User.Role.MANAGER},
        format="json",
    )
    assert changed.status_code == 200
    pending.refresh_from_db()
    assert pending.role == User.Role.MANAGER
    assert AuditEvent.objects.filter(
        actor=admin, action__startswith="USER_ROLE_CHANGED:"
    ).exists()

    suspended = client.post(
        f"/api/v1/admin/users/{pending.pk}/suspend/", {}, format="json"
    )
    assert suspended.status_code == 200
    assert authenticated_client(pending).get("/api/v1/manager/me/").status_code == 401


@pytest.mark.django_db
def test_admin_rejects_mass_assignment_self_role_change_and_invalid_transition():
    admin = create_user(email="admin@example.com", role=User.Role.ADMIN, is_staff=True)
    worker = create_user()
    client = authenticated_client(admin)

    response = client.post(
        f"/api/v1/admin/users/{worker.pk}/change-role/",
        {"role": User.Role.MANAGER, "is_active": False},
        format="json",
    )
    assert response.status_code == 400
    worker.refresh_from_db()
    assert worker.role == User.Role.WORKER and worker.is_active
    assert (
        client.post(
            f"/api/v1/admin/users/{admin.pk}/change-role/",
            {"role": User.Role.WORKER},
            format="json",
        ).status_code
        == 400
    )
    assert (
        client.post(
            f"/api/v1/admin/users/{worker.pk}/activate/", {}, format="json"
        ).status_code
        == 400
    )


@pytest.mark.django_db
def test_last_active_admin_cannot_be_suspended_and_missing_object_is_404():
    admin = create_user(email="admin@example.com", role=User.Role.ADMIN, is_staff=True)
    client = authenticated_client(admin)
    assert (
        client.post(
            f"/api/v1/admin/users/{admin.pk}/suspend/", {}, format="json"
        ).status_code
        == 400
    )
    admin.refresh_from_db()
    assert admin.is_active and admin.role == User.Role.ADMIN
    assert client.get(f"/api/v1/admin/users/{uuid.uuid4()}/").status_code == 404
