from django.contrib.auth.backends import ModelBackend
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed

from apps.users.models import User


class ActiveAccountBackend(ModelBackend):
    """Authenticate only accounts that are both enabled and approved."""

    def user_can_authenticate(self, user: User) -> bool:
        return user.status == User.Status.ACTIVE and super().user_can_authenticate(user)


class ActiveAccountJWTAuthentication(JWTAuthentication):
    """Reject tokens as soon as their account is disabled or changes status."""

    def get_user(self, validated_token):
        user = super().get_user(validated_token)
        if not user.is_active or user.status != User.Status.ACTIVE:
            raise AuthenticationFailed("Authentication credentials were not provided.")
        return user
