import logging

import pytest
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APIClient
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken

from apps.audit.models import AuditEvent
from apps.users.models import User
from tests.factories import create_user

PASSWORD = "A-strong-test-password-2026!"
NEW_PASSWORD = "A-different-strong-password-2026!"


def login(client, email="active.worker@example.com", password=PASSWORD):
    return client.post(
        "/api/v1/auth/login/", {"email": email, "password": password}, format="json"
    )


@pytest.mark.django_db
def test_valid_login_and_me():
    user = create_user()
    client = APIClient()
    response = login(client)
    assert response.status_code == 200
    assert response.data["data"]["user"] == {
        "id": str(user.id),
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "role": user.role,
    }
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['data']['access']}")
    assert client.get("/api/v1/auth/me/").status_code == 200


@pytest.mark.django_db
def test_unknown_email_and_wrong_password_are_indistinguishable():
    create_user()
    client = APIClient()
    wrong = login(client, password="wrong-password")
    unknown = login(client, email="unknown@example.com")

    assert wrong.status_code == unknown.status_code == 401

    wrong_error = wrong.data["error"]
    unknown_error = unknown.data["error"]

    assert wrong_error["code"] == unknown_error["code"]
    assert wrong_error["message"] == unknown_error["message"]
    assert wrong_error["details"] == unknown_error["details"]


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("status_value", "is_active"),
    [
        (User.Status.PENDING, True),
        (User.Status.SUSPENDED, True),
        (User.Status.ACTIVE, False),
    ],
)
def test_unavailable_accounts_cannot_login(status_value, is_active):
    create_user(status=status_value, is_active=is_active)
    assert login(APIClient()).status_code == 401


@pytest.mark.django_db
def test_refresh_rotation_blacklist_and_logout():
    create_user()
    client = APIClient()
    tokens = login(client).data["data"]
    rotated = client.post(
        "/api/v1/auth/refresh/", {"refresh": tokens["refresh"]}, format="json"
    )
    assert rotated.status_code == 200
    assert rotated.data["data"]["refresh"] != tokens["refresh"]
    assert (
        client.post(
            "/api/v1/auth/refresh/", {"refresh": tokens["refresh"]}, format="json"
        ).status_code
        == 400
    )

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    current_refresh = rotated.data["data"]["refresh"]
    assert (
        client.post(
            "/api/v1/auth/logout/", {"refresh": current_refresh}, format="json"
        ).status_code
        == 204
    )
    assert (
        client.post(
            "/api/v1/auth/refresh/", {"refresh": current_refresh}, format="json"
        ).status_code
        == 400
    )
    assert AuditEvent.objects.filter(action="LOGOUT").exists()


@pytest.mark.django_db
def test_change_password_revokes_all_refresh_tokens():
    user = create_user()
    client = APIClient()
    tokens = login(client).data["data"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    response = client.post(
        "/api/v1/auth/change-password/",
        {"current_password": PASSWORD, "new_password": NEW_PASSWORD},
        format="json",
    )
    assert response.status_code == 204
    user.refresh_from_db()
    assert user.check_password(NEW_PASSWORD)
    assert BlacklistedToken.objects.filter(token__user=user).exists()
    assert AuditEvent.objects.filter(actor=user, action="PASSWORD_CHANGED").exists()


@pytest.mark.django_db
@override_settings(
    REST_FRAMEWORK={
        "DEFAULT_THROTTLE_RATES": {
            "login": "1/minute",
        },
    }
)
def test_login_is_rate_limited():
    cache.clear()

    create_user()
    client = APIClient()

    assert login(client, password="wrong").status_code == 401
    assert login(client, password="wrong").status_code == 429

@pytest.mark.django_db
def test_credentials_and_tokens_are_absent_from_logs(caplog):
    create_user()
    client = APIClient()

    with caplog.at_level(logging.INFO, logger="security.authentication"):
        tokens = login(client).data["data"]

    text = caplog.text

    assert PASSWORD not in text
    assert tokens["access"] not in text
    assert tokens["refresh"] not in text