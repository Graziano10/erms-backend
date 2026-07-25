import pytest
from django.contrib.auth import authenticate
from django.contrib.auth.hashers import identify_hasher
from rest_framework.test import APIClient

from apps.authentication.serializers import UserSerializer
from apps.users.models import User

pytestmark = pytest.mark.django_db


def payload(**overrides):
    data = {
        "email": "Worker@Example.com",
        "first_name": "Mario",
        "last_name": "Rossi",
        "password": "Secure-registration-2026!",
        "password_confirmation": "Secure-registration-2026!",
    }
    data.update(overrides)
    return data


def test_valid_registration_is_safe_and_pending(client: APIClient) -> None:
    response = client.post(
        "/api/v1/auth/register/", payload(), content_type="application/json"
    )
    assert response.status_code == 201
    user = User.objects.get()
    assert user.email == "worker@example.com"
    assert user.role == User.Role.WORKER
    assert user.status == User.Status.PENDING
    assert user.is_active is False
    assert user.password != payload()["password"]
    assert user.check_password(payload()["password"])
    assert identify_hasher(user.password).algorithm == "argon2"
    assert not (
        {"password", "password_confirmation", "is_staff", "is_active"}
        & response.json()["data"].keys()
    )


def test_privileged_registration_field_is_rejected(client: APIClient) -> None:
    response = client.post(
        "/api/v1/auth/register/", payload(role="ADMIN"), content_type="application/json"
    )
    assert response.status_code == 400
    assert not User.objects.exists()


def test_duplicate_email_is_case_insensitive(client: APIClient) -> None:
    assert (
        client.post(
            "/api/v1/auth/register/", payload(), content_type="application/json"
        ).status_code
        == 201
    )
    response = client.post(
        "/api/v1/auth/register/",
        payload(email="WORKER@EXAMPLE.COM"),
        content_type="application/json",
    )
    assert response.status_code == 400


@pytest.mark.parametrize(
    "changes",
    [
        {"password": "short", "password_confirmation": "short"},
        {"password_confirmation": "different-password-2026!"},
    ],
)
def test_invalid_password_is_rejected(client: APIClient, changes) -> None:
    response = client.post(
        "/api/v1/auth/register/", payload(**changes), content_type="application/json"
    )
    assert response.status_code == 400


def test_pending_account_cannot_authenticate() -> None:
    User.objects.create_user(
        email="pending@example.com",
        password="Secure-registration-2026!",
        first_name="P",
        last_name="User",
    )
    assert (
        authenticate(email="pending@example.com", password="Secure-registration-2026!")
        is None
    )


def test_suspended_account_cannot_authenticate() -> None:
    password = "Secure-registration-2026!"
    User.objects.create_user(
        email="suspended@example.com",
        password=password,
        first_name="Suspended",
        last_name="User",
        status=User.Status.SUSPENDED,
        is_active=True,
    )
    assert authenticate(email="suspended@example.com", password=password) is None


def test_public_serializer_cannot_modify_privileges() -> None:
    assert set(UserSerializer.Meta.fields) == {
        "id",
        "email",
        "first_name",
        "last_name",
        "role",
        "status",
    }
    assert UserSerializer.Meta.read_only_fields == UserSerializer.Meta.fields
