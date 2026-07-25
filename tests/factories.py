from apps.users.models import User


def create_user(**overrides) -> User:
    values = {
        "email": "active.worker@example.com",
        "first_name": "Active",
        "last_name": "Worker",
        "password": "A-strong-test-password-2026!",
        "status": User.Status.ACTIVE,
        "is_active": True,
    }
    values.update(overrides)
    return User.objects.create_user(**values)
