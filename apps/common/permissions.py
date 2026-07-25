from rest_framework.permissions import BasePermission

from apps.users.models import User


class _HasRole(BasePermission):
    role: str

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.status == User.Status.ACTIVE
            and user.role == self.role
        )

    def has_object_permission(self, request, view, obj) -> bool:
        return self.has_permission(request, view)


class IsWorker(_HasRole):
    role = User.Role.WORKER


class IsManager(_HasRole):
    role = User.Role.MANAGER


class IsAdmin(_HasRole):
    role = User.Role.ADMIN


class IsSelf(BasePermission):
    """Object permission for endpoints exposing only the authenticated account."""

    def has_object_permission(self, request, view, obj) -> bool:
        return bool(request.user.is_authenticated and obj.pk == request.user.pk)
