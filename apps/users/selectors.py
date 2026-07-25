from django.db.models import QuerySet

from .models import User


def users_visible_to_admin(*, actor: User) -> QuerySet[User]:
    if actor.role != User.Role.ADMIN:
        return User.objects.none()
    return User.objects.all().order_by("email")
