from django.http import Http404

from .models import Request


def requests_for_user(user):
    """Return only records visible to the caller; access is denied by default."""
    if not user.is_authenticated or not user.is_active:
        return Request.objects.none()
    if user.role in {user.Role.MANAGER, user.Role.ADMIN}:
        return Request.objects.all()
    return Request.objects.filter(requester=user)


def get_request_for_user(*, user, request_id):
    try:
        return requests_for_user(user).get(pk=request_id)
    except Request.DoesNotExist as exc:
        raise Http404 from exc
