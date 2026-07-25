from django.contrib.auth.backends import ModelBackend

from apps.users.models import User


class ActiveAccountBackend(ModelBackend):
    """Authenticate only accounts that are both enabled and approved."""

    def user_can_authenticate(self, user: User) -> bool:
        return user.status == User.Status.ACTIVE and super().user_can_authenticate(user)
