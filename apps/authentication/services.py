from django.db import transaction
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)

from apps.audit.models import AuditEvent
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


@transaction.atomic
def change_password(*, user: User, new_password: str) -> None:
    locked_user = User.objects.select_for_update().get(pk=user.pk)
    locked_user.set_password(new_password)
    locked_user.save(update_fields=("password", "updated_at"))
    for token in OutstandingToken.objects.filter(user=locked_user):
        BlacklistedToken.objects.get_or_create(token=token)
    AuditEvent.objects.create(actor=locked_user, action="PASSWORD_CHANGED")


def record_logout(*, user: User) -> None:
    AuditEvent.objects.create(actor=user, action="LOGOUT")
