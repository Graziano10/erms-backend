from django.db import transaction

from apps.users.models import User


@transaction.atomic
def register_user(
    *, email: str, first_name: str, last_name: str, password: str
) -> User:
    return User.objects.create_user(
        email=email,
        first_name=first_name,
        last_name=last_name,
        password=password,
    )
