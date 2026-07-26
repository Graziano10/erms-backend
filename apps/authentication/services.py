from django.db import transaction
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)

from apps.audit.services import record_audit
from apps.users.models import User


@transaction.atomic
def register_user(
    *, email: str, first_name: str, last_name: str, password: str
) -> User:
    user = User.objects.create_user(
        email=email,
        first_name=first_name,
        last_name=last_name,
        password=password,
    )
    record_audit(
        actor=user,
        action="account.registered",
        entity_type="user",
        entity_id=user.pk,
        new_values={"status": user.status, "role": user.role},
    )
    return user

@transaction.atomic
def change_password(*, user: User, new_password: str) -> None:
    locked_user = User.objects.select_for_update().get(pk=user.pk)
    locked_user.set_password(new_password)
    locked_user.save(update_fields=("password", "updated_at"))

    for token in OutstandingToken.objects.filter(user=locked_user):
        BlacklistedToken.objects.get_or_create(token=token)

    record_audit(
        actor=locked_user,
        action="PASSWORD_CHANGED",
        entity_type="user",
        entity_id=locked_user.pk,
    )


def record_logout(*, user: User) -> None:
    record_audit(
        actor=user,
        action="LOGOUT",
        entity_type="user",
        entity_id=user.pk,
    )
